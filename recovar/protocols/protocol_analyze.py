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

from pyworkflow.constants import BETA
import pyworkflow.protocol.params as params
from pyworkflow.utils import Message

from pwem.objects import SetOfVolumes, Volume

from .protocol_base import RecovarProtocolBase
from .protocol_pipeline import RecovarPipeline

OUTPUT_VOLUMES = 'volumes'


class RecovarAnalyze(RecovarProtocolBase):
    """ Samples the latent space of a recovar pipeline with k-means and
    reconstructs a volume at each of the cluster centers (recovar analyze). """
    _label = 'analyze'
    _devStatus = BETA
    _possibleOutputs = {OUTPUT_VOLUMES: SetOfVolumes}

    def _defineParams(self, form: params.Form):
        form.addSection(label=Message.LABEL_INPUT)

        form.addParam('pipelineProtocol', params.PointerParam,
                      pointerClass=RecovarPipeline,
                      important=True,
                      label='Pipeline protocol',
                      allowsNull=False,
                      help='Finished recovar pipeline to analyze.'
                      )

        form.addParam('zDim', params.IntParam, default=10,
                      label='Latent dimension',
                      help='One of the latent dimensions computed by the '
                           'pipeline protocol.'
                      )

        form.addParam('numberOfClusters', params.IntParam, default=20,
                      label='Number of clusters',
                      help='Number of k-means clusters used to sample the '
                           'latent space.'
                      )

        self._defineGpuParams(form)

    # --------------------------- STEPS functions ------------------------------

    def _insertAllSteps(self):
        self._insertFunctionStep(self.runRecovarStep)
        self._insertFunctionStep(self.createOutputStep)

    def runRecovarStep(self):
        args = ['analyze', self._getPipelineProtocol()._getOutputDir()]
        args += ['-o', self._getOutputDirectory()]
        args += ['--zdim', self.zDim.get()]
        args += ['--n-clusters', self.numberOfClusters.get()]

        self._runRecovar(args)

    def createOutputStep(self):
        outputVolumes = SetOfVolumes.create(self._getPath())
        outputVolumes.setSamplingRate(
            self._getVolumeSamplingRate(self._getOutputVolumeFile(0))
        )

        for i in range(self.numberOfClusters.get()):
            vol = Volume(location=self._getOutputVolumeFile(i))
            vol.setHalfMaps([self._getOutputHalfMapFile(i, 1),
                             self._getOutputHalfMapFile(i, 2)])
            outputVolumes.append(vol)

        self._defineOutputs(**{OUTPUT_VOLUMES: outputVolumes})
        self._defineSourceRelation(self.pipelineProtocol, outputVolumes)

    # --------------------------- INFO functions ---------------------------------
    def _validate(self):
        errors = []

        pipeline = self._getPipelineProtocol()
        if not pipeline.isFinished():
            errors.append('The selected pipeline protocol must be finished.')
        if self.zDim.get() not in pipeline._getZDims():
            errors.append('The latent dimension must be one of those '
                          'computed by the pipeline protocol: '
                          + pipeline.zDims.get())

        return errors

    # --------------------------- UTILS functions --------------------------------
    def _getPipelineProtocol(self) -> RecovarPipeline:
        return self.pipelineProtocol.get()

    def _getOutputDirectory(self, *paths) -> str:
        return self._getExtraPath('analysis', *paths)

    def _getOutputVolumeFile(self, index: int) -> str:
        return self._getOutputDirectory('kmeans', 'center%03d.mrc' % index)

    def _getOutputHalfMapFile(self, index: int, half: int) -> str:
        return self._getOutputDirectory(
            'kmeans', 'center%03d_half%d_unfil.mrc' % (index, half)
        )
