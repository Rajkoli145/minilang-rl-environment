class Environment:
    def __init__(self, enclosing=None):
        self.values = {}
        self.mutable_vars = set()
        self.enclosing = enclosing

    def define(self, name, value, mutable=False):
        self.values[name] = value
        if mutable:
            self.mutable_vars.add(name)

    def assign(self, name, value):
        if name in self.values:
            if name not in self.mutable_vars:
                raise RuntimeError(f"Cannot reassign immutable variable '{name}'")
            self.values[name] = value
            return
        if self.enclosing:
            self.enclosing.values[name] = value
            return
        raise RuntimeError(f"Undefined variable '{name}'")

    def get(self, name):
        if name in self.values:
            return self.values[name]
        if self.enclosing:
            return self.enclosing.get(name)
        raise RuntimeError(f"Undefined variable '{name}'")

    def has(self, name):
        if name in self.values:
            return True
        if self.enclosing:
            return self.enclosing.has(name)
        return False
