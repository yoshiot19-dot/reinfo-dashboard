# REINFO · Dashboard Minero Perú — Documento de Proyecto

Handoff para continuar el desarrollo en Claude Code.  
Todos los archivos fuente se regeneran desde los Excel originales.

---

## Archivos entregables actuales

| Archivo | Tamaño | Descripción |
| :---- | :---- | :---- |
| `REINFO_Dashboard_Mapa.html` | 2.4 MB | Dashboard plantas de beneficio (2,518 registros) |
| `REINFO_Nacional_Dashboard.html` | 4.3 MB | Dashboard REINFO nacional (43,891 registros) |
| `REINFO_Plantas_Beneficio.kml` | — | Puntos para Google Earth |

Ambos dashboards son **archivos HTML autónomos** — se abren con doble clic en cualquier navegador. No requieren servidor, frameworks ni dependencias instaladas.

---

## Fuentes de datos

```
uploads/
├── 2026_03_29_REINFO_s_de_Beneficio_a_Nivel_Nacional.xlsx   # Plantas beneficio
├── LISTADO_REINFO_AL_29_05_25.xlsx                           # REINFO nacional
├── CMI_WGS84_17S.zip                                         # Catastro minero zona 17S
├── CMI_WGS84_18S.zip                                         # Catastro minero zona 18S
└── CMI_WGS84_19S.zip                                         # Catastro minero zona 19S
```

### Excel Plantas Beneficio (`2026_03_29_REINFO_s_de_Beneficio_a_Nivel_Nacional.xlsx`)

- **Header en fila 0**, datos desde fila 1 (saltar primera fila con `df.iloc[1:]`)  
- Columnas clave:

| Columna | Contenido |
| :---- | :---- |
| `MINERO INFORMAL` | Nombre del titular |
| `TIPO DE PERSONA`  | JURIDICA / NATURAL |
| `REGISTRO ÚNICO DE CONTRIBUYENTE (RUC)` | RUC 11 dígitos |
| `UBICACIÓN GEOGRÁFICA` | Departamento |
| `Unnamed: 11` | Provincia |
| `Unnamed: 12` | Distrito |
| `PUNTO/S DE FORMALIZACIÓN`  | Zona UTM (17, 18, 19\) |
| `Unnamed: 14` | Norte WGS84 (1er punto) |
| `Unnamed: 15` | Este WGS84 (1er punto) |
| `ESTADO ACTUAL`  | Estado IGAFOM: EVALUACIÓN / APROBADO / PRESENTADO / SIN ESTADO |
| `INSTRUMENTOS DE GESTIÓN AMBIENTAL PRESENTADO` | Tipo IGAFOM |
| `MACRO REGIÓN DE UBICACIÓN`  | Macro región |
| `ANA` | Estado permiso ANA |
| `SERFOR` | Estado permiso SERFOR |
| `SERNANP` | Estado permiso SERNANP |

### Excel REINFO Nacional (`LISTADO_REINFO_AL_29_05_25.xlsx`)

- **Header en fila 0**, datos desde fila 1  
- Columnas renombradas en orden:

```py
df.columns = ['N','RUC','MINERO','CODIGO_DM','DERECHO_MINERO','DEPARTAMENTO',
              'PROVINCIA','DISTRITO','ZONA_UTM','NORTE_PSAD56','ESTE_PSAD56',
              'NORTE_WGS84_1P','ESTE_WGS84_1P','NORTE_WGS84_2P','ESTE_WGS84_2P',
              'ESTADO_INSCRIPCION','TIPO_ACTIVIDAD']
```

- `ESTADO_INSCRIPCION`: VIGENTE / SUSPENDIDO  
- `TIPO_ACTIVIDAD`: BENEFICIO / EXPLOTACIÓN  
- Persona: RUC empieza con `10` \= Natural, `20` \= Jurídica  
- Coordenadas usadas: `NORTE_WGS84_1P` / `ESTE_WGS84_1P` \+ `ZONA_UTM`

### Shapefile Catastro (`CMI_WGS84_*S.zip`)

Cada zip contiene: `.shp`, `.dbf`, `.shx`, `.prj`, `.sbn`, `.sbx`

- Coordenadas UTM WGS84 (zona 17S, 18S o 19S)  
- Campos DBF relevantes:

| Campo | Contenido |
| :---- | :---- |
| `CONCESION` | Nombre de la concesión |
| `TIT_CONCES` | Titular |
| `LEYENDA` | Estado: TITULADO / TRAMITE / EXTINGUIDO / BLOQUEADO |
| `SUSTANCIA` | M (metálica) / N (no metálica) |
| `DEPA` / `PROVI` / `DISTRI` | Ubicación |

---

## Arquitectura técnica

### Stack

- **Cero dependencias externas** — todo embebido en el HTML  
- Python para procesamiento de datos (pandas, struct, zlib)  
- JavaScript ES5 puro para el runtime del browser  
- Canvas API para el mapa (motor propio, sin Leaflet)

### Estructura del HTML

```
HTML
├── <style>          CSS completo inline
├── <script #1>      MiniMap engine (~11KB) — motor de mapa canvas
├── <script #2>      CatastroLayer (~6KB) — renderizador de polígonos
└── <script #3>      App + datos comprimidos (~2-4MB)
```

### MiniMap Engine (Script \#1)

Motor de mapa canvas propio sin dependencias. Expone `window.MM`:

```javascript
// Clases disponibles
MM.Map(elementId, {lat, lon, zoom})  // Mapa principal
MM.TileLayer(urlTemplate, opts)       // Capa de tiles
MM.Marker(lat, lon, opts)             // Marcador circular
MM.BarChart(canvasId, labels, vals, colors)  // Gráfico de barras

// API Map
lmap.addLayer(layer)
lmap.removeLayer(layer)
lmap.addMarker(marker)
lmap.clearMarkers()
lmap.drawMarkers()
lmap.flyTo(lat, lon, zoom)
lmap.getZoom()
lmap.onZoom(callback)
lmap.addZoomCtrl()

// API Marker
marker._ph = '<html>'    // Popup HTML (clic)
marker._th = '<html>'    // Tooltip HTML (hover)
```

**Tile URL templates soportados:**

```
{z} {x} {y}  → OSM estándar
{z} {y} {x}  → Esri (y antes que x)
{s}          → subdominio a/b/c rotatorio
```

**Capas de mapa usadas:**

```javascript
// Satélite base
'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'

// Overlay límites + nombres (transparente sobre satélite)
'https://server.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}'

// OSM estándar
'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'

// Topográfico
'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png'
```

### CatastroLayer (Script \#2)

Decodifica y renderiza polígonos del catastro minero. Expone `window.CatastroLayer`:

```javascript
var layer = new CatastroLayer(base64string)
layer.decode(function(n) { /* n = número de polígonos cargados */ })
layer.visible = true/false
layer.draw(ctx, ox, oy, z, w, h)   // llamado por MiniMap automáticamente
layer.hitTest(sx, sy, map)          // → {name, tit, estado} o null

// Constantes disponibles tras decode:
ESTADOS_NAME  // ['TITULADO','TRAMITE','EXTINGUIDO','BLOQUEADO','OTROS']
ESTADOS_COL   // {0: {fill, stroke}, ...}
```

**Colores del catastro:**

- 0 TITULADO: azul `rgba(26,79,156,...)`  
- 1 TRAMITE: naranja `rgba(200,122,0,...)`  
- 2 EXTINGUIDO: gris `rgba(107,127,150,...)`  
- 3 BLOQUEADO: rojo `rgba(180,30,30,...)`

### Codificación de datos

#### Plantas Beneficio

Los datos van en binario comprimido (zlib) \+ base64. Cada registro:

```
11 bytes  RUC fijo (padded con '0')
1 byte    len(minero)
N bytes   minero UTF-8 (max 70)
1 byte    tipo_i        → D.tipo[]
1 byte    depto_i       → D.depto[]
2 bytes   dist_i u16    → D.dist[]
1 byte    prov_i        → D.prov[]
1 byte    zona          (17/18/19)
1 byte    estado_igafom_i → D.estado_igafom[]
1 byte    igafom_tipo_i   → D.igafom_tipo[]
1 byte    macro_i         → D.macro[]
1 byte    ana_i           → D.ana[]
1 byte    serfor_i        → D.serfor[]
1 byte    sernanp_i       → D.sernanp[]
4 bytes   lat f32
4 bytes   lon f32
```

**Diccionarios D (en el HTML como JSON):**

```json
{
  "tipo":         ["JURIDICA","NATURAL"],
  "depto":        ["ANCASH","APURIMAC",...],
  "prov":         [...],
  "dist":         [...],
  "estado_igafom":["APROBADO","EVALUACIÓN","PRESENTADO","SIN ESTADO"],
  "igafom_tipo":  ["IGAFOM CORRECTIVO - VU2","IGAFOM CORRECTIVO Y PREVENTIVO - VU2",...],
  "macro":        ["CENTRO","COSTA","LIMA M.","LIMA P.","NORTE","ORIENTE","SUR"],
  "ana":          ["APROBADO","DEVUELTO","NO","OBSERVADO","PENDIENTE"],
  "serfor":       [...],
  "sernanp":      [...]
}
```

**Índices de row en JS (array ALL):**

```
row[0]  = ruc
row[1]  = minero
row[2]  = tipo_i       (0=JURIDICA, 1=NATURAL)
row[3]  = depto_i
row[4]  = dist_i
row[5]  = prov_i
row[6]  = zona
row[7]  = estado_igafom_i  (0=APROBADO, 1=EVALUACIÓN, 2=PRESENTADO, 3=SIN ESTADO)
row[8]  = igafom_tipo_i
row[9]  = macro_i
row[10] = ana_i
row[11] = serfor_i
row[12] = sernanp_i
row[13] = lat
row[14] = lon
```

#### REINFO Nacional

Similar, pero row layout:

```
row[0]  = ruc
row[1]  = minero
row[2]  = tipo_i      → D.tipo[]  (0=JURIDICA, 1=NATURAL)
row[3]  = depto_i
row[4]  = dist_i
row[5]  = prov_i
row[6]  = zona
row[7]  = estado_i    → D.estado[]  (0=SUSPENDIDO, 1=VIGENTE)
row[8]  = tipo_act_i  → D.tipo[]  (0=BENEFICIO, 1=EXPLOTACIÓN)  ← ojo: mismo D.tipo
row[9]  = persona     char code: N=78, J=74, O=79
row[10] = lat
row[11] = lon
```

#### Catastro (binario propio)

```
4 bytes  n_total u32
Por cada polígono:
  1 byte   len(name)
  1 byte   len(tit)
  N bytes  name UTF-8
  M bytes  tit UTF-8
  1 byte   estado (0=TITULADO,1=TRAMITE,2=EXTINGUIDO,3=BLOQUEADO,4=OTROS)
  1 byte   sustancia (0=M,1=N,2=otro)
  2 bytes  npts u16
  4 bytes  lon0 i32 *10000
  4 bytes  lat0 i32 *10000
  npts-1 x (2 bytes dlon i16, 2 bytes dlat i16)  ← deltas *10000
```

Decompresión usa `DecompressionStream('deflate')` — requiere Chrome 80+, Firefox 113+, Edge 80+, Safari 16.4+.

---

## Pipeline de regeneración

Para regenerar desde cero con datos actualizados:

### 1\. Instalar dependencias Python

```shell
pip install pandas openpyxl
```

### 2\. Procesar plantas de beneficio

```py
import pandas as pd, json, math, struct, zlib, base64

def utm2ll(e, n, zone):
    """Convierte UTM WGS84 a lat/lon. zone=17,18,19. Southern hemisphere."""
    a=6378137.0;f=1/298.257223563;b=a*(1-f);e2=1-(b/a)**2
    ep2=e2/(1-e2);k0=0.9996
    x=e-500000.0;y=n-10000000.0
    lon0=math.radians((zone-1)*6-180+3)
    M=y/k0;mu=M/(a*(1-e2/4-3*e2**2/64-5*e2**3/256))
    e1=(1-math.sqrt(1-e2))/(1+math.sqrt(1-e2))
    phi1=mu+(3*e1/2-27*e1**3/32)*math.sin(2*mu)+(21*e1**2/16-55*e1**4/32)*math.sin(4*mu)+(151*e1**3/96)*math.sin(6*mu)
    N1=a/math.sqrt(1-e2*math.sin(phi1)**2);T1=math.tan(phi1)**2
    C1=ep2*math.cos(phi1)**2;R1=a*(1-e2)/(1-e2*math.sin(phi1)**2)**1.5
    D=x/(N1*k0)
    lat=phi1-(N1*math.tan(phi1)/R1)*(D**2/2-(5+3*T1+10*C1-4*C1**2-9*ep2)*D**4/24)
    lon_r=(D-(1+2*T1+C1)*D**3/6+(5-2*C1+28*T1-3*C1**2+8*ep2+24*T1**2)*D**5/120)/math.cos(phi1)
    return round(math.degrees(lat),5), round(math.degrees(lon0+lon_r),5)

df = pd.read_excel('2026_03_29_REINFO_s_de_Beneficio_a_Nivel_Nacional.xlsx', header=0)
df = df.iloc[1:].copy()

records = []
for _, row in df.iterrows():
    n = pd.to_numeric(row['Unnamed: 14'], errors='coerce')
    e = pd.to_numeric(row['Unnamed: 15'], errors='coerce')
    z = pd.to_numeric(row['PUNTO/S DE FORMALIZACIÓN '], errors='coerce')
    if pd.isna(n) or pd.isna(e) or pd.isna(z) or z == 0: continue
    try:
        lat, lon = utm2ll(float(e), float(n), int(z))
        if not (-20 < lat < 0 and -85 < lon < -65): continue
    except: continue
    ruc = str(row['REGISTRO ÚNICO DE CONTRIBUYENTE (RUC)']).strip().replace('.0','')
    ruc = ruc if ruc.isdigit() else ''
    records.append({
        'ruc': ruc[:11], 'minero': str(row['MINERO INFORMAL'])[:70],
        'tipo': str(row['TIPO DE PERSONA ']),
        'depto': str(row['UBICACIÓN GEOGRÁFICA']),
        'prov': str(row['Unnamed: 11']), 'dist': str(row['Unnamed: 12']),
        'zona': int(z), 'estado_igafom': str(row['ESTADO ACTUAL ']),
        'igafom_tipo': str(row['INSTRUMENTOS DE GESTIÓN AMBIENTAL PRESENTADO'])[:50],
        'macro': str(row['MACRO REGIÓN DE UBICACIÓN ']).strip(),
        'ana': str(row['ANA']), 'serfor': str(row['SERFOR']),
        'sernanp': str(row['SERNANP']), 'lat': lat, 'lon': lon,
    })
```

### 3\. Codificar a binario

```py
fields = ['tipo','depto','prov','dist','estado_igafom','igafom_tipo','macro','ana','serfor','sernanp']
D = {f: sorted(set(r[f] for r in records)) for f in fields}

buf = bytearray()
buf += struct.pack('<I', len(records))
for r in records:
    ruc_b    = r['ruc'].encode()[:11].ljust(11, b'0')
    minero_b = r['minero'].encode('utf-8')[:70]
    buf += ruc_b
    buf += struct.pack('B', len(minero_b))
    buf += minero_b
    buf += struct.pack('<BBHBBBBBBBBff',
        D['tipo'].index(r['tipo']),
        D['depto'].index(r['depto']),
        D['dist'].index(r['dist']),
        D['prov'].index(r['prov']),
        r['zona'],
        D['estado_igafom'].index(r['estado_igafom']),
        D['igafom_tipo'].index(r['igafom_tipo']),
        D['macro'].index(r['macro']),
        D['ana'].index(r['ana']),
        D['serfor'].index(r['serfor']),
        D['sernanp'].index(r['sernanp']),
        r['lat'], r['lon'],
    )

b64 = base64.b64encode(zlib.compress(bytes(buf), 9)).decode()
dicts_json = json.dumps(D, ensure_ascii=False, separators=(',',':'))
```

### 4\. Procesar catastro (shapefiles)

```py
import struct

def read_shp(path):
    shapes = []
    with open(path, 'rb') as f:
        header = f.read(100)
        file_len = struct.unpack('>i', header[24:28])[0] * 2
        f.seek(100); pos = 100
        while pos < file_len - 8:
            try:
                hdr = f.read(8)
                if len(hdr) < 8: break
                content_len = struct.unpack('>i', hdr[4:8])[0] * 2
                pos += 8; content = f.read(content_len); pos += content_len
                if len(content) < 44: continue
                stype = struct.unpack('<i', content[0:4])[0]
                if stype not in (5,15,25): continue
                num_parts = struct.unpack('<i', content[36:40])[0]
                num_points = struct.unpack('<i', content[40:44])[0]
                off = 44
                parts = [struct.unpack('<i', content[off+i*4:off+i*4+4])[0] for i in range(num_parts)]
                off += num_parts*4
                points = [struct.unpack('<2d', content[off+i*16:off+i*16+16]) for i in range(num_points)]
                shapes.append({'parts': parts, 'points': points})
            except: break
    return shapes

def read_dbf(path):
    with open(path, 'rb') as f:
        f.read(4)
        num_records = struct.unpack('<I', f.read(4))[0]
        header_size = struct.unpack('<H', f.read(2))[0]
        record_size = struct.unpack('<H', f.read(2))[0]
        f.read(20)
        fields = []
        while True:
            b = f.read(1)
            if b == b'\r': break
            name = (b + f.read(10)).rstrip(b'\x00').decode('latin-1')
            ftype = f.read(1).decode()
            f.read(4); length = struct.unpack('B', f.read(1))[0]; f.read(15)
            fields.append((name, length))
        f.seek(header_size)
        records = []
        for _ in range(num_records):
            if f.read(1) == b'*': f.read(record_size-1); continue
            rec = {}
            for name, length in fields:
                rec[name] = f.read(length).decode('latin-1').strip()
            records.append(rec)
    return records

# RDP simplification
def rdp(pts, tol):
    if len(pts) <= 2: return pts
    dmax=0; idx=0; end=len(pts)-1
    x0,y0=pts[0]; x1,y1=pts[end]; dx=x1-x0; dy=y1-y0; denom=dx*dx+dy*dy
    for i in range(1,end):
        xi,yi=pts[i]
        if denom==0: d=math.sqrt((xi-x0)**2+(yi-y0)**2)
        else:
            t=max(0,min(1,((xi-x0)*dx+(yi-y0)*dy)/denom))
            d=math.sqrt((xi-x0-t*dx)**2+(yi-y0-t*dy)**2)
        if d>dmax: dmax,idx=d,i
    if dmax>tol: return rdp(pts[:idx+1],tol)[:-1]+rdp(pts[idx:],tol)
    return [pts[0],pts[end]]

ESTADOS_CAT = ['TITULADO','TRAMITE','EXTINGUIDO','BLOQUEADO','OTROS']
```

### 5\. Integrar en HTML

El HTML final se construye concatenando:

1. `<style>` CSS  
2. `<script>` MiniMap engine (copiar de HTML existente, bloque 1\)  
3. `<script>` CatastroLayer (copiar de HTML existente, bloque 2\)  
4. `<script>` App JS con datos inyectados via `.replace()`

```py
# Patron de inyección
app_js = app_template \
    .replace("'__B64__'",    f"'{plants_b64}'") \
    .replace("'__CATB64__'", f"'{catastro_b64}'") \
    .replace('__DICTS__',    dicts_json)
```

---

## Mejoras pendientes / backlog

### Alta prioridad

- [ ] **Sincronizar filtros ↔ mapa**: al hacer clic en un punto del mapa, resaltar su fila en la tabla  
- [ ] **Exportar CSV**: botón para descargar los registros filtrados como `.csv`  
- [ ] **Punto en catastro**: al buscar por RUC, verificar si el punto cae dentro de una concesión y mostrarlo en el popup  
- [ ] **Cluster de marcadores**: con 43k puntos el mapa se satura; implementar clustering para zoom \< 10

### Media prioridad

- [ ] **Actualización automática**: script Python que detecte nuevo Excel y regenere el HTML  
- [ ] **Comparador**: vista side-by-side plantas beneficio vs REINFO nacional  
- [ ] **Filtro por estado ANA/SERFOR/SERNANP** en plantas  
- [ ] **Estadísticas de catastro**: al activar la capa, mostrar conteo de concesiones visibles

### Baja prioridad

- [ ] **Modo offline completo**: embeber tiles base de Perú para uso sin internet  
- [ ] **Historial de versiones**: selector de corte de fecha para comparar cambios

---

## Paleta de colores (Ocean Partners style)

```css
--navy:      #0d2340   /* Fondo topbar, KPIs, markers stroke */
--gold:      #c8a243   /* Acento principal, borde topbar */
--gold-lt:   #e0bc6a   /* Texto sobre navy */
--cream:     #f5f1eb   /* Fondo principal */
--cream2:    #ede8df   /* Fondo secundario, barras vacías */
--white:     #ffffff
--muted:     #6b7f96   /* Texto secundario */

/* Estados IGAFOM */
--eval:   #c87a00   /* Evaluación — naranja oscuro */
--apro:   #1a7a40   /* Aprobado — verde */
--pres:   #1a4f9c   /* Presentado — azul */
--none:   #6b7f96   /* Sin estado — gris */

/* Tipo persona */
--juridica: #7b3fbf  /* Jurídica — morado */
--natural:  #0e7490  /* Natural — cian */

/* Catastro */
TITULADO:   rgba(26,79,156,0.5)   azul
TRAMITE:    rgba(200,122,0,0.4)   naranja
BLOQUEADO:  rgba(180,30,30,0.4)   rojo
EXTINGUIDO: rgba(107,127,150,0.3) gris
```

---

## GitHub Pages

- Repo: subir `REINFO_Dashboard_Mapa.html` como `index.html`  
- Settings → Pages → Branch: main → / (root) → Save  
- URL: `https://<usuario>.github.io/<repo>/`  
- Para actualizar: Add file → Upload files → `index.html` → Commit changes  
- Propagación: 1–2 minutos tras el commit

---

## Notas técnicas importantes

1. **DecompressionStream** necesaria para decode — Chrome 80+, Firefox 113+, Edge 80+, Safari 16.4+. Sin fallback implementado.  
     
2. **Límite de rendimiento del mapa**: con \>20k marcadores visibles simultáneamente el canvas puede lagear en PCs lentas. El código actual no tiene clustering; considerar implementar para el dashboard nacional.  
     
3. **Catastro layer order**: el orden correcto es `base tile → catastro → reference overlay → markers`. Si se agrega la capa de catastro después del overlay de referencia, los límites quedan tapados.  
     
4. **RUC padding**: los RUCs de personas naturales tienen 11 dígitos; al codificar se padea con `'0'` a la izquierda. Al buscar, el código intenta tanto con como sin padding.  
     
5. **Coordenadas f32 vs f64**: se usa `Float32` en el binario para ahorrar espacio (4 bytes vs 8). La precisión es \~5 decimales, suficiente para un punto en el mapa (\~1m de precisión).  
     
6. **Catastro CORS**: los servidores WMS de INGEMMET (geocatmin.ingemmet.gob.pe) bloquean peticiones cross-origin desde el browser. Por eso el catastro está **embebido en el HTML** como base64, no cargado dinámicamente.

