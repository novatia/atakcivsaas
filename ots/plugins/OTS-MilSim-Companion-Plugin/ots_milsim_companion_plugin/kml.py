# Esportazione KML delle tracce del replay (evento e partita).
#
# Parte dalle tracce di replay.build_tracks: stesse attribuzioni, squadre e colori
# del player. Per ogni operatore due elementi:
#   - «Percorso»: LineString (o Point con una sola posizione), che leggono tutti;
#   - «Posizioni»: gx:Track, ogni fix con il suo orario UTC più velocità, direzione
#     e batteria. È l'estensione di Google Earth: chi non la conosce la ignora.
# Niente quota: quella del GPS non è affidabile, le tracce sono appoggiate al suolo.

import re
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

MIMETYPE = "application/vnd.google-earth.kml+xml"
# Tracce senza squadra: stessi colori e stesso ordine di RP_COLORS in ui/index.html
FREE_COLORS = ["#3cb44b", "#f58231", "#911eb4", "#42d4f4", "#f032e6", "#808000",
               "#9a6324", "#469990", "#bfef45", "#dcbeff", "#aaffc3", "#fabed4"]
# (nome, tipo, etichetta, indice nel punto [t, lat, lon, velocità, direzione, batteria])
FIELDS = [("speed", "float", "Velocità (m/s)", 3), ("heading", "int", "Direzione (°)", 4),
          ("battery", "int", "Batteria (%)", 5)]
_INVALID_XML = re.compile("[^\t\n\r\u0020-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")


def filename(title: str, day: str) -> str:
    """Nome del file solo ASCII, valido su ogni sistema: replay-<titolo>-<giorno>.kml"""
    ascii_title = unicodedata.normalize("NFKD", title or "").encode("ascii", "ignore").decode()
    slug = re.sub(r"[^A-Za-z0-9]+", "-", ascii_title).strip("-")[:60].strip("-")
    return "-".join(part for part in ("replay", slug, day) if part) + ".kml"


def _color(rgb: str) -> str:
    """#RRGGBB → aabbggrr, l'ordine del KML."""
    return f"ff{rgb[5:7]}{rgb[3:5]}{rgb[1:3]}".lower()


def _when(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _add(parent, tag: str, text=None, **attrs):
    node = ET.SubElement(parent, tag, attrs)
    if text is not None:
        node.text = _INVALID_XML.sub("", str(text))
    return node


def build_kml(title: str, tracks: list, team_names: dict, team_colors: dict, tz) -> bytes:
    """Documento KML, una cartella per squadra e dentro una per operatore. `tz`: fuso
    del campo, per gli orari nelle descrizioni (quelli dei punti sono in UTC)."""
    root = ET.Element("kml", {"xmlns": "http://www.opengis.net/kml/2.2",
                              "xmlns:gx": "http://www.google.com/kml/ext/2.2"})
    doc = _add(root, "Document")
    _add(doc, "name", title)

    colors = []
    free = 0
    for track in tracks:
        color = team_colors.get(track["team"]) if track["team"] else None
        if not color:
            color = FREE_COLORS[free % len(FREE_COLORS)]
            free += 1
        colors.append(color)
    for i, color in enumerate(colors):
        style = _add(doc, "Style", id=f"t{i}")
        _add(_add(style, "IconStyle"), "color", _color(color))
        line = _add(style, "LineStyle")
        _add(line, "color", _color(color))
        _add(line, "width", 3)
    schema = _add(doc, "Schema", id="fix")
    for name, kind, label, _ in FIELDS:
        _add(_add(schema, "gx:SimpleArrayField", name=name, type=kind), "displayName", label)

    folders: dict = {}
    for i, track in enumerate(tracks):
        team = track["team"]
        if team not in folders:
            folders[team] = _add(doc, "Folder")
            _add(folders[team], "name", (team_names.get(team) or team) if team else "Senza squadra")
        # Lo stesso fix arrivato da più strade (più telefoni, gateway) una volta sola
        points = [p for n, p in enumerate(track["points"]) if n == 0 or p[:3] != track["points"][n - 1][:3]]
        # La radio abbinata duplica il telefono: spenta all'apertura, come nel player
        visible = "0" if track.get("paired_with") else "1"

        folder = _add(folders[team], "Folder")
        _add(folder, "name", track["callsign"])
        _add(folder, "visibility", visible)
        first, last = (datetime.fromtimestamp(p[0], tz).strftime("%d/%m/%Y %H:%M:%S") for p in (points[0], points[-1]))
        kind = "Tag LoRa Meshtastic" if track["kind"] == "tag" else "EUD ATAK"
        _add(folder, "description", f"{kind} · {len(points)} posizioni · {first} → {last}")

        path = _add(folder, "Placemark")
        _add(path, "name", track["callsign"])
        _add(path, "visibility", visible)
        _add(path, "styleUrl", f"#t{i}")
        shape = _add(path, "LineString" if len(points) > 1 else "Point")
        if len(points) > 1:
            _add(shape, "tessellate", 1)
        _add(shape, "coordinates", " ".join(f"{p[2]},{p[1]}" for p in points))

        fixes = _add(folder, "Placemark")
        _add(fixes, "name", f"{track['callsign']} · posizioni con orario")
        _add(fixes, "visibility", visible)
        _add(fixes, "styleUrl", f"#t{i}")
        gx = _add(fixes, "gx:Track")
        _add(gx, "altitudeMode", "clampToGround")
        for p in points:
            _add(gx, "when", _when(p[0]))
        for p in points:
            _add(gx, "gx:coord", f"{p[2]} {p[1]} 0")
        data = _add(_add(gx, "ExtendedData"), "SchemaData", schemaUrl="#fix")
        for name, _, _, column in FIELDS:
            array = _add(data, "gx:SimpleArrayData", name=name)
            for p in points:
                _add(array, "gx:value", "" if p[column] is None else p[column])

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
