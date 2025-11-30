import pytest
from run import calculate_cpa

def test_cpa_calculation():
    assert calculate_cpa(100, 10) == 10
    assert calculate_cpa(50, 5) == 10
    assert calculate_cpa(0, 0) is None
    assert calculate_cpa(100, 0) is None

def test_merge_rows():
    # Імітація агрегації
    spend1, conv1 = 100, 10
    spend2, conv2 = 50, 5
    total_spend = spend1 + spend2
    total_conv = conv1 + conv2
    cpa = calculate_cpa(total_spend, total_conv)
    assert total_spend == 150
    assert total_conv == 15
    assert cpa == 10