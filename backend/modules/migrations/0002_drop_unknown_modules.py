from django.db import migrations


def drop_unknown_modules(apps, schema_editor):
    """删掉注册表里已经不存在的模块配置（例如早期占位的 finance / outreach）。"""
    from modules.registry import MODULE_MAP

    DepartmentModule = apps.get_model("modules", "DepartmentModule")
    DepartmentModule.objects.exclude(module_key__in=list(MODULE_MAP.keys())).delete()


class Migration(migrations.Migration):
    dependencies = [("modules", "0001_initial")]

    operations = [migrations.RunPython(drop_unknown_modules, migrations.RunPython.noop)]