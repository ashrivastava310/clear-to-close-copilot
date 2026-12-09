"""Ports: interfaces the application needs from the outside world.

Adapters in ``infrastructure`` implement these protocols. Use cases depend only on the
protocols, which keeps them testable with fakes and independent of any vendor.
"""

from clear_to_close.application.ports.clock import Clock
from clear_to_close.application.ports.health import HealthProbe
from clear_to_close.application.ports.order_store import OrderStore
from clear_to_close.application.ports.risk_model import RiskModel, RiskModelProvider
from clear_to_close.application.ports.unit_of_work import UnitOfWork

__all__ = ["Clock", "HealthProbe", "OrderStore", "RiskModel", "RiskModelProvider", "UnitOfWork"]
