import pytest
from crm.workflow import get_allowed_next_statuses, is_valid_transition, normalize_status


def test_workflow_state_machine_simple():
    # Ordered -> Delivered, Cancelled
    allowed = get_allowed_next_statuses("ordered", "simple")
    assert "delivered" in allowed
    assert "cancelled" in allowed
    assert "fitted" not in allowed

    # Delivered -> Fitted, In Retouch, Cancelled
    allowed_del = get_allowed_next_statuses("delivered", "simple")
    assert "fitted" in allowed_del
    assert "in_retouch" in allowed_del

    # Fitted -> Terminal
    assert get_allowed_next_statuses("fitted", "simple") == []


def test_workflow_state_machine_complexe():
    # Ordered -> Armature Delivered
    allowed_ord = get_allowed_next_statuses("ordered", "complexe")
    assert "armature_delivered" in allowed_ord

    # Armature Delivered -> Armature Fitted
    allowed_arm_del = get_allowed_next_statuses("armature_delivered", "complexe")
    assert "armature_fitted" in allowed_arm_del

    # Armature Fitted -> Biscuit Delivered
    allowed_arm_fit = get_allowed_next_statuses("armature_fitted", "complexe")
    assert "biscuit_delivered" in allowed_arm_fit

    # Biscuit Delivered -> Biscuit Fitted
    allowed_bisc_del = get_allowed_next_statuses("biscuit_delivered", "complexe")
    assert "biscuit_fitted" in allowed_bisc_del

    # Biscuit Fitted -> Final Delivered
    allowed_bisc_fit = get_allowed_next_statuses("biscuit_fitted", "complexe")
    assert "delivered" in allowed_bisc_fit

    # Delivered -> Final Fitted
    allowed_final_del = get_allowed_next_statuses("delivered", "complexe")
    assert "fitted" in allowed_final_del


def test_workflow_is_valid_transition():
    assert is_valid_transition("ordered", "armature_delivered", "complexe") is True
    assert is_valid_transition("armature_delivered", "armature_fitted", "complexe") is True
    assert is_valid_transition("biscuit_delivered", "biscuit_fitted", "complexe") is True
    assert is_valid_transition("delivered", "fitted", "complexe") is True
    assert is_valid_transition("commandee", "delivered", "simple") is True
