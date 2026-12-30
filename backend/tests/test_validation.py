"""Data quality validation unit tests."""

from app.providers.validation import (
    degrees_to_compass,
    validate_coordinates,
    validate_metric,
    validate_weather_record,
)


def test_validate_coordinates():
    assert validate_coordinates(13.0827, 80.2707)[0] is True
    assert validate_coordinates(95.0, 80.0)[0] is False
    assert validate_coordinates(13.0, -200.0)[0] is False


def test_validate_metric_rejects_out_of_range():
    val, err = validate_metric("humidity", 150)
    assert val is None
    assert err is not None

    val, err = validate_metric("temperature", "not-a-number")
    assert val is None
    assert err is not None

    val, err = validate_metric("pressure", 1011.2)
    assert val == 1011.2
    assert err is None


def test_validate_weather_record_preserves_valid_and_nulls_invalid():
    cleaned, issues = validate_weather_record({
        "temperature": 31.5,
        "humidity": -10,
        "wind_speed": 18.0,
        "precipitation": float("nan"),
    })
    assert cleaned["temperature"] == 31.5
    assert cleaned["wind_speed"] == 18.0
    assert cleaned["humidity"] is None
    assert cleaned["precipitation"] is None
    assert len(issues) == 2


def test_degrees_to_compass_from_convention():
    assert degrees_to_compass(0) == "N"
    assert degrees_to_compass(90) == "E"
    assert degrees_to_compass(180) == "S"
    assert degrees_to_compass(270) == "W"
    assert degrees_to_compass(None) is None
