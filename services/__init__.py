# services/__init__.py
# This file makes the "services" folder a Python package

from .aiService import DebateConductor
from .mlJudge import DebateRegressionJudge

__all__ = ['DebateConductor', 'DebateRegressionJudge']