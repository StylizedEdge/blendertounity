import bpy
import os
import math
from mathutils import Matrix

bl_info = {
    "name": "Blender to Unity",
    "author": "Kims",
    "version": (1, 8),
    "blender": (4, 0, 0),
    "location": "View3D > UI > Unity Export",
    "description": "Export selected objects to Unity FBX with options",
    "category": "Import-Export",
}

# Property Group for Settings
class UnityExportSettings(bpy.types.PropertyGroup):
    export_mode: bpy.props.EnumProperty(
        name="Export Selection Setting",
        items=[
            ('SEPARATE', "Export Separated Meshes", "Export each selected mesh as a separate FBX file"),
            ('PARENT', "Parent as Root", "Export parent object and its children as one FBX file named after the parent"),
        ],
        default='SEPARATE'
    )
    apply_scale: bpy.props.BoolProperty(name="Apply Scale", default=True)
    apply_rotation: bpy.props.BoolProperty(name="Apply Rotation", default=True)
    apply_location: bpy.props.BoolProperty(name="Apply Location", default=False)
    move_to_origin: bpy.props.BoolProperty(name="Move to World Origin", default=True)
    export_path: bpy.props.StringProperty(
        name="Export Path",
        subtype='DIR_PATH',
        default=""
    )

def unity_icon():
    return 'EXPORT'

class EXPORT_OT_blender_to_unity(bpy.types.Operator):
    bl_idname = "export.blender_to_unity"
    bl_label = "Export to Unity"
    bl_description = "Export selected objects to Unity FBX"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        settings = context.scene.unity_export_settings

        if not context.selected_objects:
            self.report({'ERROR'}, "No objects selected for export")
            return {'CANCELLED'}

        # Validate export path
        export_path = bpy.path.abspath(settings.export_path)
        if not export_path or not os.path.exists(export_path):
            self.report({'ERROR'}, "Please specify a valid export path")
            return {'CANCELLED'}

        try:
            if not os.path.isdir(export_path):
                os.makedirs(export_path, exist_ok=True)
        except Exception as e:
            self.report({'ERROR'}, f"Invalid export path: {str(e)}")
            return {'CANCELLED'}

        minusNinety = Matrix.Rotation(math.radians(-90.0), 4, 'X')
        plusNinety = Matrix.Rotation(math.radians(90.0), 4, 'X')
        obs = context.selected_objects
        original_locations = {ob: ob.location.copy() for ob in obs}
        original_rotations = {ob: ob.rotation_euler.copy() for ob in obs}
        original_scales = {ob: ob.scale.copy() for ob in obs}

        if settings.export_mode == 'PARENT':
            parents = set(ob.parent for ob in obs if ob.parent)
            if len(parents) > 1:
                self.report({'WARNING'}, "Multiple parents detected; exporting top-level parents")
            targets = parents if parents else obs
        else:
            targets = obs

        for ob in targets:
            bpy.ops.object.select_all(action='DESELECT')
            ob.select_set(True)
            context.view_layer.objects.active = ob

            if settings.move_to_origin:
                ob.location = (0, 0, 0)
            else:
                ob.location = original_locations[ob]

            ob.matrix_world = minusNinety @ ob.matrix_world
            bpy.ops.object.transform_apply(
                rotation=settings.apply_rotation,
                location=settings.apply_location,
                scale=settings.apply_scale
            )
            ob.matrix_world = plusNinety @ ob.matrix_world

            filename = os.path.join(export_path, ob.name + '.fbx')
            try:
                bpy.ops.export_scene.fbx(
                    filepath=filename,
                    use_selection=True,
                    apply_scale_options='FBX_SCALE_UNITS',
                    axis_forward='Z',
                    axis_up='Y',
                    use_mesh_modifiers=True,
                    mesh_smooth_type='OFF'
                )
                self.report({'INFO'}, f"Exported {ob.name} to {filename}")
            except Exception as e:
                self.report({'ERROR'}, f"Failed to export {ob.name}: {str(e)}")
                return {'CANCELLED'}

            # Restore location, rotation, and scale
            ob.location = original_locations[ob]
            ob.rotation_euler = original_rotations[ob]
            ob.scale = original_scales[ob]

        # Reselect original objects
        for ob in obs:
            ob.select_set(True)

        bpy.ops.ed.undo()
        bpy.ops.ed.undo()  # Undo the export operation to restore original transforms

        self.report({'INFO'}, "Export to Unity FBX completed")
        return {'FINISHED'}

class EXPORT_PT_blender_to_unity_panel(bpy.types.Panel):
    bl_label = "Blender to Unity"
    bl_idname = "EXPORT_PT_blender_to_unity_panel"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Unity Export"

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        settings = scene.unity_export_settings

        layout.operator(EXPORT_OT_blender_to_unity.bl_idname, text="Export to Unity", icon=unity_icon())
        
        layout.label(text="Export Selection Setting")
        layout.prop(settings, "export_mode")
        
        layout.label(text="Apply Transformations")
        layout.prop(settings, "apply_scale")
        layout.prop(settings, "apply_rotation")
        layout.prop(settings, "apply_location")
        layout.prop(settings, "move_to_origin")
        
        layout.label(text="Export Path")
        layout.prop(settings, "export_path")

def register():
    try:
        bpy.utils.register_class(UnityExportSettings)
        bpy.types.Scene.unity_export_settings = bpy.props.PointerProperty(type=UnityExportSettings)
        bpy.utils.register_class(EXPORT_OT_blender_to_unity)
        bpy.utils.register_class(EXPORT_PT_blender_to_unity_panel)
    except Exception as e:
        print(f"Failed to register addon: {str(e)}")

def unregister():
    try:
        bpy.utils.unregister_class(EXPORT_PT_blender_to_unity_panel)
        bpy.utils.unregister_class(EXPORT_OT_blender_to_unity)
        bpy.utils.unregister_class(UnityExportSettings)
        del bpy.types.Scene.unity_export_settings
    except Exception as e:
        print(f"Failed to unregister addon: {str(e)}")

if __name__ == "__main__":
    register()