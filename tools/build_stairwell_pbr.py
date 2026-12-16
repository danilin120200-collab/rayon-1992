"""UE4.27 editor-only material build. Set RAYON_PBR_SOURCE to the verified source-map directory."""
import hashlib
import json
import os
from pathlib import Path
import unreal as u

ROOT = '/Game/Rayon1992/Materials/StairwellPBR'
DESIGNS = (
    ('painted_concrete', 'LandingOilPaint', (0.66, 0.98, 0.84), 0.83, 0.62, 0.27, 0.68),
    ('painted_plaster_wall', 'UpperWallPlaster', (0.95, 0.90, 0.78), 0.64, 0.48, 0.63, 0.92),
    ('concrete_floor', 'WornStairConcrete', (0.98, 0.99, 1.04), 0.90, 0.73, 0.62, 0.94),
)
M = u.MaterialEditingLibrary
A = u.EditorAssetLibrary
asset_tools = u.AssetToolsHelpers.get_asset_tools()
source = Path(os.environ['RAYON_PBR_SOURCE'])
manifest_file = Path(__file__).resolve().parents[1] / 'docs' / 'stairwell-pbr-sources.json'
records = json.loads(manifest_file.read_text(encoding='utf-8-sig'))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def texture(record, name):
    file = source / record['file']
    if sha(file) != record['sha256']:
        raise RuntimeError('Source map differs from licensed manifest: ' + str(file))
    task = u.AssetImportTask()
    for key, value in {
        'filename': str(file), 'destination_path': ROOT + '/Textures',
        'destination_name': name, 'automated': True,
        'replace_existing': True, 'save': False}.items():
        task.set_editor_property(key, value)
    asset_tools.import_asset_tasks([task])
    tex = A.load_asset(ROOT + '/Textures/' + name)
    if not tex or tex.blueprint_get_size_x() != 1024 or tex.blueprint_get_size_y() != 1024:
        raise RuntimeError('Unexpected import or 1K dimensions: ' + name)
    kind = record['map']
    tex.set_editor_property('srgb', kind == 'diff')
    tex.set_editor_property('compression_settings', {
        'diff': u.TextureCompressionSettings.TC_DEFAULT,
        'arm': u.TextureCompressionSettings.TC_MASKS,
        'nor_dx': u.TextureCompressionSettings.TC_NORMALMAP,
    }[kind])
    tex.set_editor_property('flip_green_channel', False)  # source already uses DX
    if not A.save_loaded_asset(tex, False):
        raise RuntimeError('Save failed: ' + name)
    return tex

def build(design):
    slug, style, tint, contrast, normal_strength, low, high = design
    textures = {}
    suffix = {'diff':'Color', 'nor_dx':'NormalDX', 'arm':'ARM'}
    for r in records:
        if r['asset'] == slug:
            textures[r['map']] = texture(r, 'T_' + style + '_' + suffix[r['map']])
    if len(textures) != 3:
        raise RuntimeError('Incomplete maps: ' + slug)
    name = 'M_' + style
    mat = A.load_asset(ROOT + '/' + name) if A.does_asset_exist(ROOT + '/' + name) else asset_tools.create_asset(name, ROOT, u.Material, u.MaterialFactoryNew())
    M.delete_all_material_expressions(mat)

    def node(cls, x, y, **props):
        expr = M.create_material_expression(mat, getattr(u, 'MaterialExpression' + cls), x, y)
        if not expr:
            raise RuntimeError('Unable to allocate ' + cls)
        for k, v in props.items():
            expr.set_editor_property(k, v)
        return expr
    def connect(out, inp, key, pin=''):
        if not M.connect_material_expressions(out, pin, inp, key):
            raise RuntimeError('Invalid connection ' + key)
    def prop(out, key, pin=''):
        if not M.connect_material_property(out, pin, getattr(u.MaterialProperty, 'MP_' + key)):
            raise RuntimeError('Invalid material property ' + key)
    uv = node('TextureCoordinate', -1450, -180)
    tiles = node('ScalarParameter', -1450, -10, parameter_name='UV Repeat', default_value=1.0, slider_min=0.25, slider_max=8.0)
    uv_scaled = node('Multiply', -1180, -180)
    connect(uv, uv_scaled, 'A'); connect(tiles, uv_scaled, 'B')

    def sample(kind, y, sample_type):
        n = node('TextureSample', -920, y, texture=textures[kind], sampler_type=getattr(u.MaterialSamplerType, sample_type))
        connect(uv_scaled, n, 'UVs')
        return n

    color = sample('diff', -470, 'SAMPLERTYPE_COLOR')
    normal = sample('nor_dx', 15, 'SAMPLERTYPE_NORMAL')
    mask = sample('arm', 420, 'SAMPLERTYPE_MASKS')
    paint_tint = node('Constant3Vector', -465, -680, constant=u.LinearColor(*tint, 1.0))
    soft = node('LinearInterpolate', -570, -470, const_a=(0.24 if style == 'LandingOilPaint' else 0.38), const_alpha=contrast)
    if style == 'WornStairConcrete':
        # Neutralize some earth hue without losing the aggregate and wear variation.
        luminance = node('DotProduct', -840, -680)
        coefficients = node('Constant3Vector', -1100, -690, constant=u.LinearColor(0.2126,0.7152,0.0722,1.0))
        connect(color, luminance, 'A', 'RGB'); connect(coefficients, luminance, 'B')
        desat = node('LinearInterpolate', -690, -540, const_alpha=0.58)
        connect(color, desat, 'A', 'RGB'); connect(luminance, desat, 'B')
        connect(desat, soft, 'B')
    else:
        connect(color, soft, 'B', 'RGB')
    blend = node('Multiply', -280, -465)
    connect(soft, blend, 'A'); connect(paint_tint, blend, 'B')
    prop(blend, 'BASE_COLOR')

    flat = node('Constant3Vector', -520, -85, constant=u.LinearColor(0,0,1,1))
    n_lerp = node('LinearInterpolate', -315, 0, const_alpha=normal_strength)
    connect(flat, n_lerp, 'A'); connect(normal, n_lerp, 'B', 'RGB')
    unit = node('Normalize', -120, 0)
    connect(n_lerp, unit, 'VectorInput')
    prop(unit, 'NORMAL')

    rough = node('LinearInterpolate', -290, 330, const_a=low, const_b=high)
    connect(mask, rough, 'Alpha', 'G')
    prop(rough, 'ROUGHNESS')
    ao = node('LinearInterpolate', -290, 525, const_a=1.0, const_alpha=0.55)
    connect(mask, ao, 'B', 'R')
    prop(ao, 'AMBIENT_OCCLUSION')
    M.recompile_material(mat)
    if not A.save_loaded_asset(mat, False):
        raise RuntimeError('Save failed: ' + name)
    u.log('RAYON_PBR_MATERIAL_OK ' + mat.get_path_name())

for design in DESIGNS:
    build(design)
u.log('RAYON_PBR_BUILD_OK')
