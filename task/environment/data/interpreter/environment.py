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
        if self.enclosing and self.enclosing.has(name):
            self.enclosing.assign(name, value)
            return
        if name in self.values:
            self.values[name] = value
            return
        if self.enclosing:
            self.enclosing.assign(name, value)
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
