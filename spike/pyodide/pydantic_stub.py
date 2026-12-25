"""Minimal pydantic stub for the Pyodide spike (issue #107).

Only used if real pydantic cannot install in the browser. Implements
just what driverdna.config touches at import/construction time:
BaseModel with Field defaults/default_factory, ConfigDict, and
model_validator as a no-op decorator. No validation is performed;
config defaults are the shipped defaults, and the payload checksum
against desktop (real pydantic) is the proof numbers did not move.
"""


class _Field:
    def __init__(self, default=None, default_factory=None, **_kw):
        self.default = default
        self.default_factory = default_factory

    def make(self):
        if self.default_factory is not None:
            return self.default_factory()
        return self.default


def Field(default=None, default_factory=None, **kw):  # noqa: N802
    return _Field(default, default_factory, **kw)


def ConfigDict(**kw):  # noqa: N802
    return dict(kw)


def model_validator(*_a, **_kw):
    def deco(fn):
        return fn

    return deco


class BaseModel:
    def __init__(self, **kwargs):
        fields = {}
        for klass in reversed(type(self).__mro__):
            for name, val in vars(klass).items():
                if isinstance(val, _Field):
                    fields[name] = val
        for name, field in fields.items():
            setattr(self, name, kwargs.pop(name, field.make()))
        for name, val in kwargs.items():
            setattr(self, name, val)

    @classmethod
    def model_validate(cls, data):
        if isinstance(data, cls):
            return data
        return cls(**(data or {}))

    def model_dump(self):
        out = {}
        for name, val in vars(self).items():
            out[name] = val.model_dump() if isinstance(val, BaseModel) else val
        return out
