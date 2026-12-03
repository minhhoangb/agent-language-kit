"""Các kỹ năng dùng cùng giao diện nhưng quy tắc riêng."""
import importlib


def available_modules(cfg, db, today):
    modules = {}
    for name in ('grammar', 'writing', 'vocabulary', 'reading', 'listening', 'speaking'):
        module = importlib.import_module('.' + name, __name__)
        modules[name] = module.TrackerModule(cfg, db, today)
    return modules


def refresh_modules(cfg, db, today):
    for module in available_modules(cfg, db, today).values():
        module.refresh()
