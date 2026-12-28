# -*- coding: utf-8 -*-
# **************************************************************************
# *
# * Authors: Oier Lauzirika Zarrabeitia (olauzirika@cnb.csic.es)
# * Authors: Mikel Iceta Tena (miceta@cnb.csic.es)
# *
# * Spanish National Center for Biotechnology (CNB)
# *
# * This program is free software; you can redistribute it and/or modify
# * it under the terms of the GNU General Public License as published by
# * the Free Software Foundation; either version 2 of the License, or
# * (at your option) any later version.
# *
# * This program is distributed in the hope that it will be useful,
# * but WITHOUT ANY WARRANTY; without even the implied warranty of
# * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# * GNU General Public License for more details.
# *
# * You should have received a copy of the GNU General Public License
# * along with this program; if not, write to the Free Software
# * Foundation, Inc., 59 Temple Place, Suite 330, Boston, MA
# * 02111-1307  USA
# *
# *  All comments concerning this program package may be sent to the
# *  e-mail address 'scipion@cnb.csic.es'
# *
# **************************************************************************

import os

import numpy as np
from emtable import Table

from pyworkflow.utils.path import makePath
from pwem.convert.transformations import (euler_from_matrix,
                                          translation_from_matrix)
from pwem.emlib.image import ImageHandler
from pwem.objects import (SetOfParticles, Particle, SetOfParticlesFlex,
                          ParticleFlex, Transform, CTFModel, Acquisition)

from recovar.constants import RECOVAR

MRC_STACK_EXTENSIONS = ('.mrc', '.mrcs')
RANDOM_SUBSET_ATTRIBUTE = '_rlnRandomSubset'


def convertStacks(inputParticles: SetOfParticles, outputDir: str) -> dict:
    """ Recovar only reads MRC stacks. Returns a dictionary mapping each stack
    of the input particles to the absolute path recovar has to read, converting
    to outputDir those which are not stored as MRC. """
    ih = ImageHandler()
    result = {}

    for i, filename in enumerate(sorted(inputParticles.getFiles()), start=1):
        if filename.lower().endswith(MRC_STACK_EXTENSIONS):
            result[filename] = os.path.abspath(filename)
        else:
            makePath(outputDir)
            converted = os.path.join(outputDir, 'stack_%06d.mrcs' % i)
            ih.convertStack(filename, converted)
            result[filename] = os.path.abspath(converted)

    return result


def writeParticlesStar(inputParticles: SetOfParticles,
                       starFilename: str,
                       stacksDir: str):
    """ Write the input particles as a RELION (>=3.1) STAR file, from which
    recovar reads the image locations, the poses and the CTF parameters.
    Particles are written sorted by id. """
    samplingRate = inputParticles.getSamplingRate()
    acquisition: Acquisition = inputParticles.getAcquisition()
    stacks = convertStacks(inputParticles, stacksDir)

    optics = Table(columns=['rlnOpticsGroup',
                            'rlnOpticsGroupName',
                            'rlnVoltage',
                            'rlnSphericalAberration',
                            'rlnAmplitudeContrast',
                            'rlnImagePixelSize',
                            'rlnImageSize',
                            'rlnImageDimensionality'])
    optics.addRow(1,
                  'opticsGroup1',
                  acquisition.getVoltage(),
                  acquisition.getSphericalAberration(),
                  acquisition.getAmplitudeContrast(),
                  samplingRate,
                  inputParticles.getXDim(),
                  2)

    columns = ['rlnImageName',
               'rlnOpticsGroup',
               'rlnAngleRot',
               'rlnAngleTilt',
               'rlnAnglePsi',
               'rlnOriginXAngst',
               'rlnOriginYAngst',
               'rlnDefocusU',
               'rlnDefocusV',
               'rlnDefocusAngle',
               'rlnPhaseShift']
    # Keep the half-set assignment of the refinement, if any
    hasRandomSubset = inputParticles.getFirstItem().hasAttribute(
        RANDOM_SUBSET_ATTRIBUTE)
    if hasRandomSubset:
        columns.append('rlnRandomSubset')
    particles = Table(columns=columns)

    with open(starFilename, 'w') as f:
        optics.writeStar(f, tableName='optics')

        writer = Table.Writer(f)
        writer.writeTableName('particles')
        writer.writeHeader(particles.getColumns())

        particle: Particle
        for particle in inputParticles.iterItems(orderBy='id'):
            index, filename = particle.getLocation()
            rot, tilt, psi, shiftX, shiftY = _getRelionPose(
                particle.getTransform(), samplingRate)
            ctf: CTFModel = particle.getCTF()
            values = ['%06d@%s' % (index, stacks[filename]),
                      1,
                      rot, tilt, psi,
                      shiftX, shiftY,
                      ctf.getDefocusU(),
                      ctf.getDefocusV(),
                      ctf.getDefocusAngle(),
                      ctf.getPhaseShift() or 0.0]
            if hasRandomSubset:
                values.append(
                    particle.getAttributeValue(RANDOM_SUBSET_ATTRIBUTE))

            writer.writeRowValues(values)

        writer.writeNewline()


def readEmbedding(outputParticles: SetOfParticlesFlex,
                  inputParticles: SetOfParticles,
                  embeddingFilename: str):
    """ Fill the output set with the input particles, each one with the
    latent coordinates recovar estimated for it. The rows of the embedding
    follow the order of writeParticlesStar. Particle ids are preserved.
    Particles left out by recovar (NaN coordinates) are skipped. """
    embedding = np.load(embeddingFilename)
    if len(embedding) != len(inputParticles):
        raise ValueError('%s has %d rows, but there are %d input particles'
                         % (embeddingFilename, len(embedding),
                            len(inputParticles)))

    particle: Particle
    for particle, coordinates in zip(inputParticles.iterItems(orderBy='id'),
                                     embedding):
        if not np.all(np.isfinite(coordinates)):
            continue

        flexParticle = ParticleFlex(progName=RECOVAR)
        flexParticle.copyInfo(particle)
        flexParticle.setObjId(particle.getObjId())
        flexParticle.setZFlex(coordinates.tolist())
        outputParticles.append(flexParticle)


def _getRelionPose(transform: Transform, samplingRate: float) -> tuple:
    """ Convert a Scipion projection alignment to the RELION convention:
    rot, tilt and psi in degrees and the 2D origin offsets in angstroms. """
    matrix = np.linalg.inv(transform.getMatrix())
    shifts = -translation_from_matrix(matrix) * samplingRate
    angles = -np.rad2deg(euler_from_matrix(matrix, axes='szyz'))

    return angles[0], angles[1], angles[2], shifts[0], shifts[1]
