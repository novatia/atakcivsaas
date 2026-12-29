"""Esportazione KML del replay: ogni posizione con il suo orario, colori e squadre del player."""

import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

from ots_milsim_companion_plugin import kml

NS = {"k": "http://www.opengis.net/kml/2.2", "gx": "http://www.google.com/kml/ext/2.2"}
T0 = 1798531200.0   # 2026-12-29 08:00:00 UTC
COLORS = {"team_a": "#E53935", "team_b": "#1E88E5", "observers": "#616161"}


def track(callsign="ALFA-1", points=None, **extra):
    points = points or [[T0, 45.3, 8.4, 1.2, 90, 80], [T0 + 5.5, 45.301, 8.401, None, None, None]]
    return {"uid": callsign, "callsign": callsign, "kind": "eud", "team": "team_a", "points": points, **extra}


def export(*tracks):
    return ET.fromstring(kml.build_kml("Prova <1> & co", list(tracks), {"team_a": "Rossi"}, COLORS, ZoneInfo("Europe/Rome")))


def texts(root, path):
    return [e.text for e in root.iterfind(path, NS)]


def test_percorso_e_posizioni_con_orario():
    root = export(track())
    assert texts(root, "k:Document/k:name") == ["Prova <1> & co"]
    assert texts(root, "k:Document/k:Folder/k:name") == ["Rossi"]
    assert texts(root, ".//k:LineString/k:coordinates") == ["8.4,45.3 8.401,45.301"]   # lon,lat
    assert texts(root, ".//gx:Track/k:when") == ["2026-12-29T08:00:00.000Z", "2026-12-29T08:00:05.500Z"]
    assert texts(root, ".//gx:coord") == ["8.4 45.3 0", "8.401 45.301 0"]
    # Un valore per posizione anche dove manca: gli array devono restare allineati
    assert texts(root, ".//gx:SimpleArrayData[@name='battery']/gx:value") == ["80", None]
    assert "09:00:00" in root.find(".//k:Folder/k:Folder/k:description", NS).text   # ora del campo


def test_colori_di_squadra_e_liberi():
    root = export(track(), track("X", team=None), track("Y", team=None))
    assert texts(root, ".//k:LineStyle/k:color") == ["ff3539e5", "ff4bb43c", "ff3182f5"]
    assert texts(root, "k:Document/k:Folder/k:name") == ["Rossi", "Senza squadra"]


def test_punto_singolo_copie_e_radio_abbinata():
    p = [T0, 45.3, 8.4, None, None, None]
    root = export(track(points=[p, list(p)], kind="tag", paired_with="PHONE"))
    assert texts(root, ".//k:Point/k:coordinates") == ["8.4,45.3"]
    assert root.find(".//k:LineString", NS) is None
    assert len(texts(root, ".//gx:coord")) == 1
    assert set(texts(root, ".//k:visibility")) == {"0"}


def test_callsign_con_caratteri_non_validi():
    assert "A<B>&C" in texts(export(track("A<B>\x00&C")), ".//k:Placemark/k:name")


def test_nome_file():
    assert kml.filename("meteorite Vercelli", "2026-12-29") == "replay-meteorite-Vercelli-2026-12-29.kml"
    assert kml.filename("Città / ../è", "2026-12-29") == "replay-Citta-e-2026-12-29.kml"
    assert kml.filename("", "2026-12-29") == "replay-2026-12-29.kml"
