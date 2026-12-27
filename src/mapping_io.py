"""Règles de genres ↔ fichier d'échange JSON ou XML.

En mémoire : {'genres': [[source, genre], ...], 'labels': [...], 'artists': [...]}.
Le JSON a la même forme que genre_mappings.json.
"""
import json
import xml.etree.ElementTree as ET

SECTIONS = ('genres', 'labels', 'artists')
FORMATS = ('json', 'xml')


def dumps(mappings: dict, fmt: str) -> str:
    """mappings = {section: {source: genre}}."""
    if fmt == 'json':
        data = {section: mappings.get(section, {}) for section in SECTIONS}
        return json.dumps(data, indent=2, ensure_ascii=False) + '\n'
    root = ET.Element('mappings')
    for section in SECTIONS:
        node = ET.SubElement(root, section)
        for source, genre in mappings.get(section, {}).items():
            ET.SubElement(node, 'rule', source=source, genre=genre)
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding='unicode') + '\n'


def loads(content: bytes) -> dict:
    """Le format est reconnu au contenu. ValueError si ce n'est pas un fichier de règles."""
    if content.lstrip(b'\xef\xbb\xbf \t\r\n').startswith(b'<'):
        try:
            root = ET.fromstring(content)
        except ET.ParseError as error:
            raise ValueError(str(error)) from error
        if root.tag != 'mappings' or not any(root.find(s) is not None for s in SECTIONS):
            raise ValueError('<mappings>')
        return {section: [[rule.get('source', ''), rule.get('genre', '')]
                          for rule in root.findall(f'{section}/rule')] for section in SECTIONS}
    data = json.loads(content)
    if not isinstance(data, dict) or not any(section in data for section in SECTIONS):
        raise ValueError(', '.join(SECTIONS))
    result = {}
    for section in SECTIONS:
        rules = data.get(section, {})
        if not isinstance(rules, dict) or not all(isinstance(v, str) for v in rules.values()):
            raise ValueError(section)
        result[section] = [list(item) for item in rules.items()]
    return result
