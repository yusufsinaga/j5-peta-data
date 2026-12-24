"""Buildings that OpenStreetMap does not have (Google, Microsoft), from Overture Maps, as GeoPackage.
Usage: python3 bangunan_overture.py <west,south,east,north> <out.gpkg>"""
import io, re, sys, time, urllib.parse, urllib.request
import concurrent.futures as cf
import pyarrow.parquet as pq
B = 'https://overturemaps-us-west-2.s3.us-west-2.amazonaws.com/'
W, So, E, N = map(float, sys.argv[1].split(','))
def ambil(u, rentang=None):
    for i in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={'Range': rentang} if rentang else {}), timeout=90).read()
        except Exception:
            if i == 5: raise
            time.sleep(2 ** i)
def daftar(q): return ambil(B + '?list-type=2&' + q).decode()
rilis = sorted(re.findall(r'<Prefix>release/([\d.\-]+)/</Prefix>', daftar('prefix=release/&delimiter=/')))[-1]
berkas = []; tok = ''
while True:
    x = daftar(f'prefix=release/{rilis}/theme=buildings/type=building/' + ('&continuation-token=' + urllib.parse.quote(tok, safe='') if tok else ''))
    berkas += zip(re.findall('<Key>([^<]*)', x), map(int, re.findall(r'<Size>(\d+)', x)))
    m = re.search('<NextContinuationToken>([^<]*)', x)
    if not m: break
    tok = m[1]
class Jauh(io.RawIOBase):
    def __init__(s, k, n): s.u, s.n, s.p = B + urllib.parse.quote(k), n, 0
    def readable(s): return True
    def seekable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = o + (0, s.p, s.n)[w]; return s.p
    def read(s, n=-1):
        n = s.n - s.p if n < 0 else min(n, s.n - s.p)
        if n <= 0: return b''
        d = ambil(s.u, f'bytes={s.p}-{s.p + n - 1}'); s.p += len(d); return d
def kelompok(b):
    md = pq.ParquetFile(Jauh(*b)).metadata; ix = {md.schema.column(i).path: i for i in range(md.num_columns)}; hasil = []
    for g in range(md.num_row_groups):
        st = lambda c: md.row_group(g).column(ix[c]).statistics
        if st('bbox.xmin').min < E and st('bbox.xmax').max > W and st('bbox.ymin').min < N and st('bbox.ymax').max > So: hasil.append((b, g))
    return hasil
with cf.ThreadPoolExecutor(24) as ex: kerja = [k for l in ex.map(kelompok, berkas) for k in l]
print('Overture', rilis, len(berkas), 'berkas,', len(kerja), 'kelompok baris', flush=True)
def baca(k):
    (b, g) = k; t = pq.ParquetFile(Jauh(*b)).read_row_group(g, columns=['geometry', 'bbox', 'sources']); o = []
    for w, bb, s in zip(t['geometry'].to_pylist(), t['bbox'].to_pylist(), t['sources'].to_pylist()):
        if W < bb['xmin'] < E and So < bb['ymin'] < N and s[0]['dataset'] != 'OpenStreetMap': o.append((w, bb['xmin'], bb['xmax'], bb['ymin'], bb['ymax']))
    return o
import sqlite3, struct, os
if os.path.exists(sys.argv[2]): os.remove(sys.argv[2])
db = sqlite3.connect(sys.argv[2]); q = db.execute
q('PRAGMA application_id=0x47504B47'); q('PRAGMA user_version=10300')
q('CREATE TABLE gpkg_spatial_ref_sys(srs_name TEXT NOT NULL, srs_id INTEGER PRIMARY KEY, organization TEXT NOT NULL, organization_coordsys_id INTEGER NOT NULL, definition TEXT NOT NULL, description TEXT)')
WGS = 'GEOGCS["WGS 84",DATUM["WGS_1984",SPHEROID["WGS 84",6378137,298.257223563]],PRIMEM["Greenwich",0],UNIT["degree",0.0174532925199433],AUTHORITY["EPSG","4326"]]'
db.executemany('INSERT INTO gpkg_spatial_ref_sys VALUES(?,?,?,?,?,?)', [('WGS 84', 4326, 'EPSG', 4326, WGS, ''), ('Undefined cartesian', -1, 'NONE', -1, 'undefined', ''), ('Undefined geographic', 0, 'NONE', 0, 'undefined', '')])
q('CREATE TABLE gpkg_contents(table_name TEXT PRIMARY KEY, data_type TEXT NOT NULL, identifier TEXT UNIQUE, description TEXT, last_change DATETIME, min_x DOUBLE, min_y DOUBLE, max_x DOUBLE, max_y DOUBLE, srs_id INTEGER)')
q('CREATE TABLE gpkg_geometry_columns(table_name TEXT NOT NULL, column_name TEXT NOT NULL, geometry_type_name TEXT NOT NULL, srs_id INTEGER NOT NULL, z TINYINT NOT NULL, m TINYINT NOT NULL, PRIMARY KEY(table_name, column_name))')
q("INSERT INTO gpkg_contents VALUES('bangunan','features','bangunan','',strftime('%Y-%m-%dT%H:%M:%fZ','now'),?,?,?,?,4326)", (W, So, E, N))
q("INSERT INTO gpkg_geometry_columns VALUES('bangunan','geom','GEOMETRY',4326,0,0)"); q('CREATE TABLE bangunan(fid INTEGER PRIMARY KEY, geom BLOB, building TEXT)')
n = 0; kepala = b'GP\0\1' + struct.pack('<i', 4326)
with cf.ThreadPoolExecutor(4) as ex:
    for o in ex.map(baca, kerja): n += len(o); db.executemany("INSERT INTO bangunan(geom, building) VALUES(?, 'yes')", ((kepala + r[0],) for r in o))
db.commit(); db.close(); print(n, 'bangunan'); assert n > 0
