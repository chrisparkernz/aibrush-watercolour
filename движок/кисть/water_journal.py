"""Editable JSON lines for watercolour. Replay accepts only painting actions."""
from dataclasses import asdict, is_dataclass
from functools import wraps
from inspect import signature
import json
from pathlib import Path

import numpy as np

from .инструмент import Кисть


def _encode(value):
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, (np.ndarray, np.generic)):
        return value.tolist()
    raise TypeError(f"Unsupported journal value: {type(value).__name__}")


def new_journal(path, **sheet):
    if path is None:
        return None
    file = Path(path).resolve()
    with file.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps({"watercolour": 1, "sheet": sheet}) + "\n")
    return file


def recorded(method):
    parameters = signature(method)

    @wraps(method)
    def record(self, *args, **kwargs):
        if self._journal is None:
            return method(self, *args, **kwargs)
        values = parameters.bind(self, *args, **kwargs).arguments
        del values["self"]
        row = json.dumps({"operation": method.__name__, "arguments": values},
                         default=_encode, allow_nan=False, ensure_ascii=False)
        result = method(self, *args, **kwargs)
        with self._journal.open("a", encoding="utf-8") as stream:
            stream.write(row + "\n")
        return result

    return record


def replay(path, canvas, pigment):
    with open(path, encoding="utf-8") as stream:
        header = json.loads(stream.readline())
        if header.get("watercolour") != 1 or "journal" in header["sheet"]:
            raise ValueError("Invalid watercolour header on line 1")
        sheet = canvas(**header["sheet"])
        actions = {fn.__name__: fn for fn in (sheet.wet, sheet.wash, sheet.drop,
                   sheet.stroke, sheet.water_brush, sheet.lift, sheet.step, sheet.dry)}
        for number, row in enumerate(stream, 2):
            try:
                event = json.loads(row)
                fn = actions[event["operation"]]
                args = event["arguments"]
                if "brush" in args:
                    args["brush"] = Кисть.из_словаря(args["brush"])
                if isinstance(args.get("pigment"), dict):
                    args["pigment"] = pigment(**args["pigment"])
                fn(**args)
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                raise ValueError(f"Invalid watercolour operation on line {number}: {exc}") from exc
    return sheet
