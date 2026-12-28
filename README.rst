===============
RECOVAR Plugin
===============

This plugin provides wrappers for several programs of `RECOVAR <https://github.com/ma-gilles/recovar>`_ software suite.

.. image:: https://img.shields.io/pypi/v/scipion-em-recovar.svg
        :target: https://pypi.python.org/pypi/scipion-em-recovar
        :alt: PyPI release

.. image:: https://img.shields.io/pypi/l/scipion-em-recovar.svg
        :target: https://pypi.python.org/pypi/scipion-em-recovar
        :alt: License

.. image:: https://img.shields.io/pypi/pyversions/scipion-em-recovar.svg
        :target: https://pypi.python.org/pypi/scipion-em-recovar
        :alt: Supported Python versions

.. image:: https://img.shields.io/sonar/quality_gate/scipion-em_scipion-em-recovar?server=https%3A%2F%2Fsonarcloud.io
        :target: https://sonarcloud.io/dashboard?id=scipion-em_scipion-em-recovar
        :alt: SonarCloud quality gate

.. image:: https://img.shields.io/pypi/dm/scipion-em-recovar
        :target: https://pypi.python.org/pypi/scipion-em-recovar
        :alt: Downloads

Installation
------------

You will need to use 3.0+ version of Scipion to be able to run these protocols. To install the plugin, you have two options:

a) Stable version

   .. code-block::

      scipion installp -p scipion-em-recovar

b) Developer's version

   * download repository

   .. code-block::

      git clone -b devel https://github.com/scipion-em/scipion-em-recovar.git

   * install

   .. code-block::

      scipion installp -p /path/to/scipion-em-recovar --devel

Supported versions
------------------

1.0.5

RECOVAR's custom CUDA kernels (its recommended, fastest configuration) are built during the installation of the
binaries if the CUDA compiler (``nvcc``) is found in the ``PATH``, in ``CUDA_HOME`` or in ``/usr/local/cuda``.
Otherwise RECOVAR tries to build them the first time it runs, and stops if it can not. In that case, either make
``nvcc`` available, or set ``RECOVAR_DISABLE_CUDA=1`` in the environment to use its slower pure JAX implementation.

Protocols
---------

* Analyze
* Pipeline


References
----------

1. Marc A. Gilles, Amit Singer, Proceedings of the National Academy of Sciences, 2025 
