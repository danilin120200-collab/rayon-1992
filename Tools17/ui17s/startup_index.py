"""Optional map-local actor index for a disposable editor/cook copy of Block."""
from collections import Counter, defaultdict
from hashlib import sha256
from typing import NamedTuple
import re

if __package__:
    from .startup import begin_play
else:
    from startup import begin_play

_MAP = '/Game/Street/Block.Block'
_BP = '/Game/Logic/BP_BlockIndex17S'
_ARRAY = 'Entries17S'
_PAIR = re.compile(
    r'\(bind (\w+) \(`GameplayStatics.GetAllActorsWithTag` "(\w+)"\)\)\s*'
    r'\(set `self\.(\w+)` \(KismetArrayLibrary.Array_Get \1 0\)\)')


class Lookup(NamedTuple):
    start: int
    end: int
    tag: str
    field: str


def candidates(source):
    """Recognise only adjacent, direct, single-consumer first assignments."""
    if _BP in source or 'boot17SRows' in source:
        raise ValueError('Actor index already present')
    start, end, rows = begin_play(source)
    counts = Counter(re.findall(r'\w+', source[start:end]))
    result = []
    for (a, _), (_, b) in zip(rows, rows[1:]):
        match = _PAIR.fullmatch(source, a, b)
        if not match:
            continue
        temp, tag, field = match.groups()
        if counts[temp] == 2 and source.find('`self.' + field + '`', start, a) == -1:
            result.append(Lookup(a, b, tag, field))
    return result


def _index_tag(entries):
    layout = '\n'.join(entry.field + '=' + entry.tag for entry in entries)
    return 'BlockIndex17S_' + sha256(layout.encode()).hexdigest()[:16]


def _rewrite(source, entries):
    """Optimise only runs of consecutive initialisations, keeping their order."""
    if not entries:
        raise ValueError('No unambiguous Block actors')
    tag = _index_tag(entries)
    output = [source[:entries[0].start],
              f'(bind boot17SRows (`GameplayStatics.GetAllActorsWithTag` "{tag}"))\n']
    cursor = entries[0].start
    i = 0
    while i < len(entries):
        j = i + 1
        while j < len(entries) and not source[entries[j-1].end:entries[j].start].strip():
            j += 1
        name = f'boot17SIndex{i}'
        array = f'(`{_BP}.{_ARRAY}` {name})'
        output.append(source[cursor:entries[i].start])
        output.append(f'''(if (and (== (KismetArrayLibrary.Array_Length boot17SRows) 1)
          (not (`KismetSystemLibrary.ParseParam` (`KismetSystemLibrary.GetCommandLine`) "RayonNoActorIndex17S")))
 (bind ({name} {name}Ok) (cast `{_BP}` (KismetArrayLibrary.Array_Get boot17SRows 0) :!pure true))
 (if {name}Ok
  (if (== (KismetArrayLibrary.Array_Length {array}) {len(entries)})
   (`KismetSystemLibrary.PrintString` "17S.Index.Batch.{i}.{j-i}" false true)
''')
        for k in range(i, j):
            entry = entries[k]
            ref = f'(KismetArrayLibrary.Array_Get {array} {k})'
            output.append(f'''   (if (`KismetSystemLibrary.IsValid` {ref})
    (if (`Actor.ActorHasTag` {ref} "{entry.tag}") (set `self.{entry.field}` {ref})))
''')
        output.append(')))\n')
        # Missing/stale entries still take the original UE lookup path.
        for entry in entries[i:j]:
            output.append(f'''(if (not (`KismetSystemLibrary.IsValid` (`self.{entry.field}`)))
 (`KismetSystemLibrary.PrintString` "17S.Index.Fallback.{entry.tag}" false true)
 {source[entry.start:entry.end]})
''')
        cursor = entries[j-1].end
        i = j
    result = ''.join(output) + source[cursor:]
    begin_play(result)
    return result


def _collect(source, actors):
    entries = candidates(source)
    target_tags = {entry.tag.casefold() for entry in entries}
    matches = defaultdict(list)
    for actor in actors:
        for tag in {str(t).casefold() for t in actor.get_editor_property('tags')} & target_tags:
            matches[tag].append(actor)
    selected, refs = [], []
    for entry in entries:
        choices = matches[entry.tag.casefold()]
        if len(choices) != 1:
            continue
        actor, = choices
        if not actor.get_path_name().startswith(_MAP + ':PersistentLevel.'):
            continue
        if actor.get_editor_property('is_editor_only_actor'):
            continue
        selected.append(entry)
        refs.append(actor)
    return selected, refs


def bake_index(source, u, world):
    """Run on a new staging copy only. Caller verifies HUD then saves BP and Block."""
    if world.get_path_name() != _MAP:
        raise ValueError('Open the staging copy of /Game/Street/Block first')
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    if u.EditorAssetLibrary.does_asset_exist(_BP):
        raise ValueError('Index asset exists. Start with a fresh cook copy.')
    level_actors = list(actors.get_all_level_actors())
    entries, refs = _collect(source, level_actors)
    rewritten = _rewrite(source, entries)
    tag = _index_tag(entries)
    if any(str(t).casefold() == tag.casefold() for a in level_actors
           for t in a.get_editor_property('tags')):
        raise ValueError('Index actor tag already in use')
    tools = u.AssetToolsHelpers.get_asset_tools()
    factory = u.BlueprintFactory()
    factory.set_editor_property('parent_class', u.Actor.static_class())
    path, name = _BP.rsplit('/', 1)
    bp = tools.create_asset(name, path, u.Blueprint, factory)
    lib = u.BlueprintEditorLibrary
    pin = lib.get_array_type(lib.get_object_reference_type(u.Actor.static_class()))
    if not bp or not lib.add_member_variable(bp, _ARRAY, pin):
        raise RuntimeError('Cannot create actor reference array')
    lib.set_blueprint_variable_instance_editable(bp, _ARRAY, True)
    lib.compile_blueprint(bp)
    index = actors.spawn_actor_from_class(lib.generated_class(bp), u.Vector(0, 0, 0), u.Rotator())
    if not index or not index.get_path_name().startswith(_MAP + ':PersistentLevel.'):
        raise RuntimeError('Wrong level for actor index')
    index.modify()
    index.set_actor_label(name)
    index.set_actor_tick_enabled(False)
    index.set_actor_enable_collision(False)
    index.set_editor_property('tags', [tag])
    index.set_editor_property(_ARRAY, refs)
    if list(index.get_editor_property(_ARRAY)) != refs:
        raise RuntimeError('Actor index lost or reordered a reference')
    u.log(f'17S.Index.Baked {tag} {len(entries)}')
    return rewritten, bp
