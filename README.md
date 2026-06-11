# REINFO · Dashboard Minero Perú

Dashboards interactivos del Registro Integral de Formalización Minera (REINFO)
del Perú. Cada dashboard es un **archivo HTML autónomo** — se abre con doble
clic en cualquier navegador moderno. Sin servidor, sin frameworks, sin
dependencias instaladas.

## Dashboards

| Archivo | Contenido | Registros |
| :------ | :-------- | :-------- |
| [`index.html`](index.html) | Plantas de beneficio + catastro minero | ~2,518 |
| [`dashboard-nacional.html`](dashboard-nacional.html) | REINFO nacional completo | ~43,891 |
| [`REINFO_Plantas_Beneficio.kml`](REINFO_Plantas_Beneficio.kml) | Puntos para Google Earth | — |

> `index.html` es la versión vigente del dashboard de Plantas de Beneficio
> (antes `REINFO_Dashboard_Mapa_8.html`). Se publica en GitHub Pages.

## Estructura

```
reinfo-dashboard/
├── index.html                 # Dashboard plantas (= GitHub Pages)
├── dashboard-nacional.html    # Dashboard nacional
├── REINFO_Plantas_Beneficio.kml
├── data/                      # Fuentes originales (Excel + shapefiles zip)
├── scripts/                   # Pipeline de regeneración Python
│   ├── utm.py                 # Conversión UTM WGS84 → lat/lon
│   ├── catastro.py            # Lectura de shapefiles + simplificación RDP
│   └── build_plantas.py       # Excel → binario comprimido + base64
├── docs/
│   └── REINFO_PROYECTO.md     # Documento técnico de handoff
└── archive/                   # Versiones antiguas (no versionado)
```

## Stack técnico

- **Cero dependencias externas** — todo embebido en el HTML
- Motor de mapa propio en Canvas (sin Leaflet), expone `window.MM`
- Capa de catastro como polígonos comprimidos (`window.CatastroLayer`)
- Datos en binario zlib + base64, decodificados con `DecompressionStream`
- JavaScript ES5 puro en el runtime del navegador

Detalle completo del formato binario, diccionarios y API en
[`docs/REINFO_PROYECTO.md`](docs/REINFO_PROYECTO.md).

## Regenerar datos

```sh
pip install pandas openpyxl
python scripts/build_plantas.py
```

> El pipeline de datos (Excel → base64) es funcional; el ensamblado final del
> HTML desde plantilla está pendiente de completar (ver TODO en
> `scripts/build_plantas.py`).

## Requisitos del navegador

`DecompressionStream('deflate')` — Chrome 80+, Firefox 113+, Edge 80+,
Safari 16.4+. No hay fallback para navegadores antiguos.
