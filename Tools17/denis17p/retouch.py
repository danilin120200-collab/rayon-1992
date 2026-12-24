"""Use matching pigment and highlights at the BrushCut mesh LODs.

Run after editor.groom() on the loaded Street/Block level. The caller saves
the world. The common helmet material and other NPCs are untouched.
"""
from pathlib import Path
import json


HERE = Path(__file__).resolve().parent
ROOT = '/Game/MetaHumans/VictorEpic132/Grooms/'
WARDROBE = '/Game/Cast/Wardrobe17/'
SHELL = ROOT + 'MI_WI_Hair_S_BrushCut_Hair_Helmet'
ROLES = {'MH17.Hero': 'Hero', 'MH17.NPC': 'Neighbor'}
PIGMENT = ('hairMelanin', 'hairRedness', 'WhiteAmount', 'HairRoughness',
           'RoughnessOverall', 'Spec0', 'Spec1', 'MelaninVariationFine')


def run():
    import unreal as ue
    E, M = ue.EditorAssetLibrary, ue.MaterialEditingLibrary
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
    assert project.parent.name == 'lab17'
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world and world.get_path_name() == '/Game/Street/Block.Block'
    original = E.load_asset(SHELL)
    assert original and original.get_editor_property('parent').get_name() == 'MI_Hair_Helmet'
    subsystem = ue.get_editor_subsystem(ue.EditorActorSubsystem)
    actors = subsystem.get_all_level_actors()
    report = {}
    for tag, role in ROLES.items():
        actor, = [a for a in actors if tag in map(str, a.tags)]
        hair, = [c for c in actor.get_components_by_class(ue.GroomComponent)
                 if c.get_name() == 'Hair17']
        assert hair.get_editor_property('use_cards')
        assert hair.get_editor_property('groom_asset').get_name() == 'GroomAsset_0'
        cards = hair.get_material(1)
        assert cards and cards.get_name() == 'MI_Groom'+role+'17P'
        path = WARDROBE+'MI_Groom'+role+'Shell17P'
        old = hair.get_material(2)
        assert old and old.get_name() in (original.get_name(), path.split('/')[-1])
        shell = (E.load_asset(path) if E.does_asset_exist(path)
                 else E.duplicate_asset(original.get_path_name(), path))
        assert shell and shell != original and shell != cards
        assert shell.get_editor_property('parent') == original.get_editor_property('parent')
        shell.modify()
        changes = {}
        # Retain the Helmet static switches and its own opacity and tangent
        # handling. Cards use different coverage maps and depth offsets.
        for key in PIGMENT:
            before = M.get_material_instance_scalar_parameter_value(original, key)
            source = M.get_material_instance_scalar_parameter_value(cards, key)
            target = source
            # A distant highlight may span less than one pixel. Reduce its
            # energy and pigment variance while retaining the role's base tone.
            if key == 'MelaninVariationFine':
                target *= .55
            if key in ('Spec0','Spec1'):
                target *= .85
            M.set_material_instance_scalar_parameter_value(shell, key, target)
            got = M.get_material_instance_scalar_parameter_value(shell, key)
            assert abs(got-target) < .001, (role, key, got, target)
            changes[key] = [round(x, 5) for x in (before, source, got)]
        M.update_material_instance(shell)
        assert E.save_loaded_asset(shell, False)
        actor.modify()
        hair.modify()
        hair.set_material(2, shell)
        assert hair.get_material(2) == shell and hair.get_material(1) == cards
        report[role] = dict(asset=path, card=cards.get_name(), slot=2,
                            keys=['stockHelmet','card','newHelmet'], changes=changes)
        print('17P distant hair', role, shell.get_path_name())
    assert len(report) == 2
    assert report['Hero']['changes']['hairMelanin'][2] != report['Neighbor']['changes']['hairMelanin'][2]
    (HERE/'retouch.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    return report
