from flask import request

from src.admin_views.base import SecureModelView
from src.enums import Permission

class RoleView(SecureModelView):
    create_template = "admin/role/create.html"
    edit_template = "admin/role/edit.html"

    column_list = ['name']

    def on_model_change(self, form, model, is_created):
        for view in self.admin._views[1:]:
            if view.is_visible():
                permissions = 0
                if request.form.get(f'{view.endpoint}-view'):
                    permissions = permissions | Permission.View.value

                if request.form.get(f'{view.endpoint}-create'):
                    permissions = permissions | Permission.Create.value

                if request.form.get(f'{view.endpoint}-edit'):
                    permissions = permissions | Permission.Edit.value

                if request.form.get(f'{view.endpoint}-delete'):
                    permissions = permissions | Permission.Delete.value

                setattr(model, f"{view.endpoint}_permissions", permissions)