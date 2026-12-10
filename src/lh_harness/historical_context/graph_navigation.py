"""LLM-callable, read-only, per-task/run graph navigation with evidence checks."""
from __future__ import annotations

from collections import Counter
import json

from .maintenance import relevance, terms
from .schema import RELATIONS, ROLE_TYPES


def tool(name, properties, required=()):
    return {'name': name, 'input_schema': {'type': 'object', 'properties': properties,
            'required': list(required), 'additionalProperties': False},
            'output_schema': {'type': 'object', 'description': 'Read-only graph data, provenance and bounded relation paths, or an explicit error; reports remain untrusted.'}}


STRING = {'type': 'string'}
NODE = {'node_id': STRING}
DIRECTION = {'type': 'string', 'enum': ['incoming', 'outgoing', 'both']}
TOOL_SCHEMAS = [
    tool('inspect_graph_overview', {}),
    tool('find_nodes_by_concept', {'concept': STRING, 'limit': {'type': 'integer', 'minimum': 1, 'maximum': 48}}, ['concept']),
    tool('inspect_node', NODE, ['node_id']),
    tool('inspect_neighbors', {**NODE, 'direction': DIRECTION, 'relations': {'type': 'array', 'items': {'type': 'string', 'enum': sorted(RELATIONS)}}}, ['node_id', 'direction']),
    tool('traverse_relation', {**NODE, 'direction': DIRECTION, 'relation': {'type': 'string', 'enum': sorted(RELATIONS)}, 'depth': {'type': 'integer', 'minimum': 1, 'maximum': 8}}, ['node_id', 'direction', 'relation', 'depth']),
    tool('read_node_details', NODE, ['node_id']),
    tool('read_raw_evidence', {**NODE, 'ref_index': {'type': 'integer', 'minimum': 0}, 'read_level': {'type': 'string', 'enum': ['raw', 'full_raw']}, 'reason': STRING}, ['node_id', 'ref_index', 'read_level', 'reason']),
]

# Machine-readable outputs, alongside prose warnings that retrieved content is data.
NODE_DESCRIPTOR_SCHEMA = {'type':'object','required':['node_id','node_type','source','metadata','summary','relation_path'],
    'properties':{'node_id':STRING,'node_type':STRING,'source':{'type':'object'},'metadata':{'type':'object'},
                  'summary':STRING,'search_description':STRING,'relation_path':{'type':'array','items':{'type':'object'}}}}
OUTPUTS = {
    'inspect_graph_overview': {'graph_version':{'type':'integer'},'root_type':STRING,'node_counts':{'type':'object'},'anchors':{'type':'array'}},
    'find_nodes_by_concept': {'nodes':{'type':'array','items':NODE_DESCRIPTOR_SCHEMA}},
    'inspect_node': {'node':NODE_DESCRIPTOR_SCHEMA},
    'inspect_neighbors': {'nodes':{'type':'array','items':NODE_DESCRIPTOR_SCHEMA}},
    'traverse_relation': {'nodes':{'type':'array','items':NODE_DESCRIPTOR_SCHEMA}},
    'read_node_details': {'node_id':STRING,'details':STRING,'raw_refs':{'type':'array','items':{'type':'object'}}},
    'read_raw_evidence': {'node_id':STRING,'text':STRING,'raw_ref':{'type':'object'}},
}
for specification in TOOL_SCHEMAS:
    properties=OUTPUTS[specification['name']]
    specification['output_schema']={'oneOf':[{'type':'object','properties':properties,'required':list(properties)},
        {'type':'object','required':['error'],'properties':{'error':STRING,'evidence_available':{'type':'boolean'}}}]}


def validate_arguments(schema, value):
    kinds = {'object': dict, 'string': str, 'integer': int, 'array': list}
    if type(value) is not kinds[schema['type']]:
        raise ValueError('navigation argument type mismatch')
    if 'enum' in schema and value not in schema['enum']:
        raise ValueError('navigation argument outside enum')
    if schema['type'] == 'object':
        if set(value) - set(schema['properties']) or set(schema['required']) - set(value):
            raise ValueError('invalid navigation argument keys')
        for key, item in value.items():
            validate_arguments(schema['properties'][key], item)
    if schema['type'] == 'array':
        for item in value:
            validate_arguments(schema['items'], item)
    if schema['type'] == 'integer' and (value < schema.get('minimum', value) or value > schema.get('maximum', value)):
        raise ValueError('navigation argument exceeds bounds')


class GraphNavigator:
    def __init__(self, store, role, round_id, config):
        if role not in ROLE_TYPES:
            raise ValueError('executor has no graph access')
        self.store, self.role, self.config = store, role, config
        self.state = store.snapshot()
        self.round_id = round_id
        self.primary = ROLE_TYPES[role]
        self.paths, self.visited, self.evidence_reads = {}, [], []
        self.unavailable={}

    def live(self, node):
        return (node['metadata']['validity'] not in {'invalid', 'superseded'} and node['metadata']['reliability'] != 'invalid'
                and int(node['source']['round_id'].split('_')[1]) < int(self.round_id.split('_')[1]))

    def node(self, key, *, visit=True):
        node = self.state['nodes'].get(key)
        if node is None or not self.live(node) or node['node_type'] == 'semantic_anchor':
            raise ValueError('node unavailable or stale')
        if node['node_type'] != self.primary and key not in self.paths:
            raise PermissionError('cross-role evidence requires an explicit authorized relation path')
        if not self.config.cross_role_retrieval and node['node_type'] != self.primary:
            raise PermissionError('cross-role retrieval is disabled')
        if node['node_type'] == self.primary:
            self.paths.setdefault(key, [])
        if self.role not in node['metadata'].get('applicable_roles', []) and node['node_type'] == self.primary:
            raise PermissionError('role not applicable to node')
        # Hash/line validation also applies to summary reads.
        try:
            for ref in node['raw_refs']:
                self.store.archive.resolve(ref)
        except (ValueError,OSError) as exc:
            self.unavailable[key]=str(exc)
            raise
        if visit and key not in self.visited:
            self.visited.append(key)
        return node

    def descriptor(self, node):
        return {**{k: node[k] for k in ['node_id', 'node_type', 'source', 'metadata', 'anchors', 'token_estimate']},
                'summary': node['content']['summary'], 'search_description': node['content']['search_description'],
                'relation_path': self.paths.get(node['node_id'], [])}

    def neighbors(self, key, direction, relations):
        self.node(key)
        depth = len(self.paths[key])
        if depth >= self.config.active_max_expansion_depth:
            return []
        found = []
        for edge in self.state['edges']:
            if edge['relation'] not in relations or edge.get('validity', 'active') != 'active':
                continue
            target = edge['target'] if direction in {'outgoing', 'both'} and edge['source'] == key else edge['source'] if direction in {'incoming', 'both'} and edge['target'] == key else None
            if target is None:
                continue
            node = self.state['nodes'][target]
            if node['node_type'] == 'semantic_anchor' or not self.live(node) or (not self.config.cross_role_retrieval and node['node_type'] != self.primary):
                continue
            for ref in edge['evidence_refs']:
                self.store.archive.resolve(ref)
            path = [*self.paths[key], edge]
            if target not in self.paths or len(path) < len(self.paths[target]):
                self.paths[target] = path
            try:
                found.append({**self.descriptor(self.node(target)), 'via_edge':edge, 'alternative_relation_path':path})
            except (ValueError,OSError):
                continue
            if len(found) >= self.config.max_candidates:
                break
        return found

    def read(self, key, level):
        node = self.node(key)
        if level == 'summary':
            return node['content']['summary']
        if level == 'details':
            source = '\n'.join(self.store.archive.resolve(r, 'details') for r in node['raw_refs'])
            return json.dumps(node['content'].get('details', {}), ensure_ascii=False) + '\nEvidence:\n' + source
        if level not in {'raw', 'full_raw'}:
            raise ValueError('invalid read level')
        values = [self.store.archive.resolve(ref, level) for ref in node['raw_refs']]
        self.evidence_reads.append({'node_id': key, 'read_level': level})
        return '\n'.join(dict.fromkeys(values))

    def call(self, name, arguments):
        schema = next((s for s in TOOL_SCHEMAS if s['name'] == name), None)
        if schema is None:
            raise ValueError('unknown graph tool')
        validate_arguments(schema['input_schema'], arguments)
        if name == 'inspect_graph_overview':
            roots = [n for n in self.state['nodes'].values() if self.live(n) and n['node_type'] == self.primary]
            anchors = {a for n in roots for a in n['anchors']}
            return {'graph_version': self.state['revision'], 'root_type': self.primary, 'node_counts': dict(Counter(n['node_type'] for n in roots)),
                    'anchors': [self.state['nodes'][a]['content'] for a in sorted(anchors)[:self.config.max_anchors]]}
        if name == 'find_nodes_by_concept':
            query = terms(arguments['concept'])
            candidates = [n for n in self.state['nodes'].values() if self.live(n) and n['node_type'] == self.primary and relevance(query, n)]
            candidates.sort(key=lambda n: (-relevance(query, n), -n['metadata'].get('utility',{}).get('retrieval_prior',0), n['node_id']))
            found=[]
            for n in candidates:
                try:found.append(self.descriptor(self.node(n['node_id'])))
                except (ValueError,OSError,PermissionError):continue
                if len(found)>=min(arguments.get('limit',12),self.config.max_candidates):break
            return {'nodes':found,'unavailable_nodes':dict(self.unavailable)}
        key = arguments['node_id']
        if name=='inspect_node' and self.state['nodes'].get(key,{}).get('node_type')==self.primary:
            self.paths[key]=[]
        node = self.node(key)
        if name == 'inspect_node':
            return {'node': self.descriptor(node)}
        if name == 'read_node_details':
            return {'node_id': key, 'details': self.read(key, 'details'), 'raw_refs': node['raw_refs']}
        if name == 'read_raw_evidence':
            if not arguments['reason'].strip() or arguments['ref_index'] >= len(node['raw_refs']):
                raise ValueError('invalid raw evidence request')
            ref = node['raw_refs'][arguments['ref_index']]
            text = self.store.archive.resolve(ref, arguments['read_level'])
            self.evidence_reads.append({'node_id': key, 'read_level': arguments['read_level']})
            return {'node_id': key, 'text': text, 'raw_ref': ref}
        if name == 'inspect_neighbors':
            return {'nodes': self.neighbors(key, arguments['direction'], set(arguments.get('relations', RELATIONS))),'unavailable_nodes':dict(self.unavailable)}
        requested = arguments['depth']
        if requested + len(self.paths[key]) > self.config.active_max_expansion_depth:
            raise ValueError('traversal depth exceeds remaining access path')
        frontier, visited, result = [key], {key}, []
        for _ in range(requested):
            following = []
            for source in frontier:
                for found in self.neighbors(source, arguments['direction'], {arguments['relation']}):
                    if found['node_id'] not in visited:
                        visited.add(found['node_id']); following.append(found['node_id']); result.append(found)
                        if len(result) >= self.config.max_candidates:
                            return {'nodes': result,'unavailable_nodes':dict(self.unavailable)}
            frontier = following
        return {'nodes': result,'unavailable_nodes':dict(self.unavailable)}
