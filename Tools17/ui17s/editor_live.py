"""UE 5.9 commandlet for the copied 17S project, never the source project."""
import hashlib
import json
import os
from pathlib import Path
import re


def require(ok, message):
    if not ok:
        raise RuntimeError(message)
    return ok


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def verify_graph(graph, reference):
    # Unreal canonicalises pure aliases. Match commands, event entries, content
    # and critical side effects. Let the compiler check the links and pin types.
    signals = ('ReceiveBeginPlay', 'ReceiveTick', 'ReceiveDrawHUD', 'World15.Visible',
               '17S.Prefs.Applied', '17S.Prefs.Saved', '17S.Screen.Reverted', 'Nav.Open',
               'Nav.Resume', 'Nav.TimeFrozen', 'Nav.PauseDrift', 'Way.Set', 'Way.Clear',
               '17S.Atlas.Route.PASS', 'UI17Pause', 'UI17Ready', 'UI17Home', 'UI17Reload',
               'RayonSettings17', 'Slot14.Saved.', 'SaveGameToSlot', 'LoadGameFromSlot',
               'SetActorLocation', 'SetGamePaused', 'SetInputMode_GameAndUIEx',
               'SetPaused', 'SetVolumeMultiplier', 'SpawnSound2D', 'PlaySound2D',
               'PrintString', 'ExecuteConsoleCommand', 'KismetSystemLibrary.Delay',
               'DrawTexture', 'DrawLine', 'DrawText', 'SetBlendSpacePosition',
               'ApplyResolutionSettings', 'ConfirmVideoMode', 'SetFrameRateLimit',
               'GameUserSettings.SaveSettings', '17S.Boot.Begin', '17S.Boot.Ready',
               '17S.FPS.Request.', '17S.FPS.Drive.', 'RayonFPS17S')
    for key in signals:
        a, b = reference.count(key), graph.count(key)
        require(a == b, f'Graph mismatch for {key} ({a} expected, {b} found)')
    require('r.PostProcessAAQuality' not in graph, 'Unexpected old AA setting')


def run():
    import unreal as ue
    project = Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir())).resolve()
    work = Path(os.environ['R17S_BUILD_ROOT']).resolve()
    require(project == work / 'Rayon1992' and project != Path(os.environ['R17S_SOURCE']).resolve()
            and not (project / '.git').exists(), 'Expected an isolated work copy')
    result = work / 'imported.json'
    require(not result.exists(), 'Refusing to reuse a build')
    plan = json.loads((work / 'plan.json').read_text('utf8'))
    require(plan['profile'] in ('player', 'qa'), 'Unknown import mode')
    candidate = (project / 'SourceArt/Block16.dsl').read_text('utf-8-sig')
    baseline = (work / 'before.dsl').read_text('utf-8-sig')
    require(sha(candidate) == plan['candidate']['sha256'] and
            sha(baseline) == plan['base']['sha256'], 'Input changed during staging')
    world = ue.EditorLoadingAndSavingUtils.load_map('/Game/Street/Block')
    require(world and world.get_path_name() == '/Game/Street/Block.Block', 'Missing Block map')
    library = ue.EditorAssetLibrary
    bp = require(library.load_asset('/Game/Logic/BP_BlockHUD'), 'Missing BP_BlockHUD')
    tool = ue.get_default_object(ue.load_class(None, '/Script/BlueprintToolsets.BlueprintDslToolset'))
    name = bp.get_path_name()
    read = lambda: str(tool.call_method('Read', (name, 'EventGraph', False)).dsl)
    before = read()
    (work / 'before-blueprint.dsl').write_text(before, 'utf8')
    verify_graph(before, baseline)
    receipt = str(tool.call_method('Write', (name, candidate, 'EventGraph')))
    (work / 'compiler.txt').write_text(receipt, 'utf8')
    require(re.search(r'\bentry_fallbacks:\s*0\b', receipt) and
            not re.search(r'(?i)(?:\berror\b|\berrors:\s*[1-9]|\bfatal\b)', receipt),
            'Failed DSL import. Inspect compiler.txt')
    ue.BlueprintEditorLibrary.compile_blueprint(bp)
    after = read()
    (work / 'after-blueprint.dsl').write_text(after, 'utf8')
    verify_graph(after, candidate)
    require(library.save_loaded_asset(bp, False), 'Failed to save the isolated HUD')
    result.write_text(json.dumps(dict(profile=plan['profile'], source=sha(candidate),
                                      readback=sha(after), asset=name, verified=True), indent=2), 'utf8')


if __name__ in ('__main__', 'builtins') or 'R17S_BUILD_ROOT' in os.environ:
    run()
