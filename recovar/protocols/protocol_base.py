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

import pyworkflow.protocol.params as params
from pyworkflow.protocol.constants import LEVEL_ADVANCED

from pwem.convert.headers import Ccp4Header
from pwem.protocols import EMProtocol

from recovar import Plugin


class RecovarProtocolBase(EMProtocol):
    """ Parameters and launcher shared by the recovar protocols. """

    def _defineGpuParams(self, form: params.Form):
        form.addHidden(params.GPU_LIST, params.StringParam, default='0',
                       expertLevel=LEVEL_ADVANCED,
                       label="Choose GPU IDs",
                       help="GPU may have several cores. Set it to zero"
                            " if you do not know what we are talking about."
                            " First core index is 0, second 1 and so on."
                       )

        form.addParam('gpuBudget', params.FloatParam,
                      label='GPU memory budget (GB)',
                      allowsNull=True,
                      expertLevel=LEVEL_ADVANCED,
                      help='Soft limit on the GPU memory used by recovar to '
                           'plan its batches. Leave it empty to use all the '
                           'memory. Lower it on a shared GPU.'
                      )

        form.addParam('gpuPreallocate', params.BooleanParam,
                      label='Preallocate GPU memory',
                      default=True,
                      expertLevel=LEVEL_ADVANCED,
                      help='By default JAX reserves most of the GPU memory '
                           'when recovar starts. Disable it on a shared GPU, '
                           'so that the memory is allocated as it is needed.'
                      )

        form.addParam('extraParams', params.StringParam,
                      label='Additional arguments',
                      default='',
                      expertLevel=LEVEL_ADVANCED,
                      help='Any other argument of the recovar command.'
                      )

    def _runRecovar(self, args: list):
        """ Run recovar with the given arguments, plus the ones of
        _defineGpuParams, on the GPUs chosen in the form. """
        if self.gpuBudget.get() is not None:
            args = args + ['--gpu-budget-gb', self.gpuBudget.get()]

        args = ' '.join(map(str, args))
        if self.extraParams.get():
            args += ' ' + self.extraParams.get()

        Plugin.runRecovar(self, 'recovar', args,
                          gpus=self.getGpuList(),
                          preallocate=self.gpuPreallocate.get())

    @staticmethod
    def _getVolumeSamplingRate(filename: str) -> float:
        """ Recovar may have downsampled the particles, so the sampling rate
        of its volumes is read from their header. """
        return Ccp4Header(filename, readHeader=True).getSampling()[0]
