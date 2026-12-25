import pytest
from app import db
from models import Station, Measurement

def test_database_storage():
    with db.session.begin():
        station = Station(name='station01')
        db.session.add(station)
        db.session.commit()
        assert Station.query.filter_by(name='station01').first() is not None

def test_database_retrieval():
    with db.session.begin():
        station = Station(name='station01')
        db.session.add(station)
        db.session.commit()
        measurement = Measurement(station_id=station.id, pollutant='CO2', value=100)
        db.session.add(measurement)
        db.session.commit()
        assert Measurement.query.filter_by(station_id=station.id).first() is not None

def test_database_duplicate_message_handling():
    with db.session.begin():
        station = Station(name='station01')
        db.session.add(station)
        db.session.commit()
        measurement1 = Measurement(station_id=station.id, pollutant='CO2', value=100)
        measurement2 = Measurement(station_id=station.id, pollutant='CO2', value=100)
        db.session.add(measurement1)
        db.session.add(measurement2)
        db.session.commit()
        assert Measurement.query.filter_by(station_id=station.id).count() == 1
