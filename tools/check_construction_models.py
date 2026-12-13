"""Resolve construction model links through layered SC2 catalogs."""

import re
import xml.etree.ElementTree as ET


def catalog_tree(path):
    return ET.parse(path, parser=ET.XMLParser(target=ET.TreeBuilder(insert_pis=True)))


def catalog_chain(catalog, record_id):
    seen = set()
    while record_id in catalog and record_id not in seen:
        seen.add(record_id)
        layers = list(reversed(catalog[record_id]))
        yield from layers
        record_id = next((record.get('parent') for record in layers if record.get('parent')), None)


def construction_model_path(models, model):
    tokens = {'id': model}
    path = None
    for record in catalog_chain(models, model):
        for child in record:
            if child.tag is ET.ProcessingInstruction and child.text.startswith('token '):
                token = ET.fromstring('<' + child.text + '/>')
                if 'value' in token.attrib:
                    tokens.setdefault(token.get('id'), token.get('value'))
        for key, value in record.attrib.items():
            tokens.setdefault(key, value)
        if path is None:
            path = record.find('Model')
    if path is None:
        return None
    resolved = re.sub(r'##(\w+)##', lambda m: tokens.get(m[1], m[0]), path.get('value', ''))
    return resolved if '##' not in resolved and resolved.lower().endswith(('.m3', '.m3a')) else None


def check_construction_models(buildable, actors, models, report):
    for unit in sorted(buildable):
        unit_actors = [aid for aid, layers in actors.items()
                       if any(a.tag == 'CActorUnit' and a.get('unitName') == unit for a in layers)]
        if not unit_actors:
            report(f'{unit}: 건설 유닛 액터 없음')
        for aid in unit_actors:
            chain = list(catalog_chain(actors, aid))

            def check_model(chain, field, default=''):
                link = next((node.get('value', '') for actor in chain
                             if (node := actor.find(field)) is not None), default)
                link = link.replace('##unitName##', unit).replace('##id##', default or aid)
                if not construction_model_path(models, link):
                    report(f'{aid}: {field} 모델 경로 해석 실패 ({link or "미정의"})')

            check_model(chain, 'BuildModel')
            check_model(chain, 'PlacementModel')
            if any(actor.find('ConstructionModel') is not None for actor in chain):
                check_model(chain, 'ConstructionModel')
            for actor in chain:
                for event in actor.findall('On'):
                    terms = event.get('Terms', '').replace('##unitName##', unit)
                    send = event.get('Send', '').replace('##unitName##', unit).split()
                    if (terms.split(';')[0] in (f'UnitConstruction.{unit}.Start', 'UnitConstruction.*.Start')
                            and len(send) >= 2 and send[0] == 'Create' and send[1].endswith(('Build', 'BuildingConstruction'))):
                        link = send[1]
                        build_actor = list(catalog_chain(actors, link))
                        if build_actor:
                            check_model(build_actor, 'Model', link)
                        else:
                            report(f'{aid}: 건설 액터 {link} 미정의')
