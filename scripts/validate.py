import pathlib
import re
import sys
import uuid
import yaml

class UniqueLoader(yaml.SafeLoader):
    pass

def unique_mapping(loader, node):
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if key in result:
            raise ValueError(f"Duplicate YAML key: {key}")
        result[key] = loader.construct_object(value_node)
    return result

UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping)

def walk(node):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)

for path in map(pathlib.Path, sys.argv[1:]):
    doc = yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueLoader)["zabbix_export"]
    assert doc["version"] == "7.4", path
    groups = {g["name"] for g in doc["template_groups"]}
    seen = set()
    for node in walk(doc):
        if "uuid" in node:
            value = node["uuid"]
            assert re.fullmatch(r"[0-9a-f]{32}", value), (path, value)
            assert uuid.UUID(value).version == 4 and uuid.UUID(value).variant == uuid.RFC_4122, value
            assert value not in seen, (path, value)
            seen.add(value)
    for template in doc["templates"]:
        assert all(g["name"] in groups for g in template["groups"]), path
    print(f"{path}: YAML, groups and {len(seen)} UUIDs OK")
