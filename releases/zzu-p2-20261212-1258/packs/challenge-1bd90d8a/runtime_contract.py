"""Parse runtime output fields and check supported structural contract rules.

Scientific content and visual review remain separate. Unsupported schema clauses
require explicit contract handling; this is not a complete JSON Schema engine.
"""
import math
import re


def fields(contract):
    if isinstance(contract,list):
        names=contract
    elif isinstance(contract,dict):
        if contract.get('type')=='object' or 'properties' in contract:
            props=contract.get('properties',{})
            required=contract.get('required',[])
            if not isinstance(props,dict) or not isinstance(required,list):
                raise ValueError('Output schema needs properties mapping and required list')
            names=list(dict.fromkeys([*props,*required]))
        else:
            names=list(contract)
    else:
        raise ValueError('Output contract must be a field list, mapping or object schema')
    if not all(isinstance(k,str) and k.strip() for k in names) or len(names)!=len(set(names)):
        raise ValueError('Output contract field names must be distinct nonempty strings')
    return names


def schema_check(value,schema,path):
    if isinstance(schema,bool):
        if not schema:raise ValueError('Contract rejects '+path)
        return
    if not isinstance(schema,dict):return
    supported={'type','properties','required','items','enum','const','additionalProperties',
               'minItems','maxItems','minLength','maxLength','minimum','maximum','exclusiveMinimum',
               'exclusiveMaximum','pattern','uniqueItems','$schema','title','description','default','examples'}
    if set(schema)-supported:
        raise ValueError('Unsupported schema rule at '+path+'; inspect the contract explicitly')
    kind=schema.get('type')
    kinds=kind if isinstance(kind,list) else [kind] if kind else []
    tests={'object':lambda: isinstance(value,dict),'array':lambda:isinstance(value,list),
           'string':lambda:isinstance(value,str),'integer':lambda:type(value)is int,
           'number':lambda:type(value)in(int,float) and math.isfinite(value),
           'boolean':lambda:type(value)is bool,'null':lambda:value is None}
    if any(k not in tests for k in kinds) or kinds and not any(tests[k]() for k in kinds):
        raise ValueError('Contract type mismatch at '+path)
    if 'enum' in schema and value not in schema['enum']:raise ValueError('Contract enum mismatch at '+path)
    if 'const' in schema and value!=schema['const']:raise ValueError('Contract constant mismatch at '+path)
    if isinstance(value,dict):
        props=schema.get('properties',{})
        for name in schema.get('required',[]):
            if name not in value:raise ValueError('Missing contract field '+path+'.'+name)
        for name,child in props.items():
            if name in value:schema_check(value[name],child,path+'.'+name)
        extra=set(value)-set(props)
        additional=schema.get('additionalProperties',True)
        if additional is False and extra:raise ValueError('Unexpected fields at '+path)
        if isinstance(additional,dict):
            for name in extra:schema_check(value[name],additional,path+'.'+name)
    if isinstance(value,list):
        if len(value)<schema.get('minItems',0) or len(value)>schema.get('maxItems',math.inf):
            raise ValueError('Contract array length mismatch at '+path)
        if schema.get('uniqueItems') and any(v in value[:i] for i,v in enumerate(value)):
            raise ValueError('Contract array has duplicate values at '+path)
        for i,item in enumerate(value):schema_check(item,schema.get('items',{}),path+'['+str(i)+']')
    if isinstance(value,str):
        if len(value)<schema.get('minLength',0) or len(value)>schema.get('maxLength',math.inf):
            raise ValueError('Contract string length mismatch at '+path)
        if 'pattern' in schema and re.search(schema['pattern'],value) is None:
            raise ValueError('Contract pattern mismatch at '+path)
    if type(value)in(int,float):
        if not math.isfinite(value):raise ValueError('Nonfinite value at '+path)
        if value<schema.get('minimum',-math.inf) or value>schema.get('maximum',math.inf):
            raise ValueError('Contract numeric range mismatch at '+path)
        if value<=schema.get('exclusiveMinimum',-math.inf) or value>=schema.get('exclusiveMaximum',math.inf):
            raise ValueError('Contract exclusive bound mismatch at '+path)


def validate(result,contract):
    names=fields(contract)
    object_schema=isinstance(contract,dict) and (contract.get('type')=='object' or 'properties' in contract)
    declarations=contract.get('properties',{}) if object_schema else contract if isinstance(contract,dict) else {}
    for name in names:
        if name not in result:raise ValueError('Missing contract field '+name)
        rule=declarations.get(name,{})
        kinds=rule.get('type',[]) if isinstance(rule,dict) else []
        if result[name] is None and not (kinds=='null' or isinstance(kinds,list) and 'null' in kinds):
            raise ValueError('Unresolved contract field '+name)
        schema_check(result[name],rule,name)
    if object_schema:schema_check(result,contract,'result')
