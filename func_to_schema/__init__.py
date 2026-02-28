import inspect
from typing import Any, Dict, get_type_hints, get_origin, get_args, Literal, Callable
import docstring_parser
from pydantic import BaseModel
import re
import warnings

def function_to_json_schema(func: Callable) -> Dict[str, Any]:
    """Converts a Python function to a JSON schema for LLM tool calling."""
    signature = inspect.signature(func)
    docstring = docstring_parser.parse(func.__doc__ or "") 
    parameters = {}
    required_params = []
    type_hints = get_type_hints(func)

    for param_name, param in signature.parameters.items():
        param_info = {}
        if param_name in type_hints:
            param_info.update(type_hint_to_json_schema(type_hints[param_name]))
        
        doc_param = next((p for p in docstring.params if p.arg_name == param_name), None)
        if doc_param and doc_param.description:
            param_info["description"] = doc_param.description

        if param.default == inspect.Parameter.empty:
            required_params.append(param_name)
        parameters[param_name] = param_info

    desc = docstring.description
    if desc: desc = re.sub(r'\s+', ' ', desc).strip()

    return {
        "type": "function",
        "function": {
            "name": func.__name__,
            "description": desc or "",
            "parameters": {
                "type": "object",
                "properties": parameters,
                "required": required_params
            }
        }
    }

def type_hint_to_json_schema(type_hint) -> Dict[str, Any]:
    if type_hint == str: return {"type": "string"}
    elif type_hint == int: return {"type": "integer"}
    elif type_hint == float: return {"type": "number"}
    elif type_hint == bool: return {"type": "boolean"}
    elif get_origin(type_hint) is list:
        args = get_args(type_hint)
        return {"type": "array", "items": type_hint_to_json_schema(args[0])} if args else {"type": "array"}
    return {"type": "string"} # Fallback