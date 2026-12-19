from django.contrib import admin

from app.models import (
    ClassroomAttempt, ClassroomQuiz, ClassroomRun, ClassroomVersion,
    NewsImage, PracticeImage, PracticeResult, Profile, RouteProgress,
)


class PlatformDataAdmin(admin.ModelAdmin):
    list_per_page = 50

    def get_model_perms(self, request):
        if self.model in (NewsImage, PracticeImage, Profile, ClassroomVersion, RouteProgress):
            return {}
        return super().get_model_perms(request)

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    has_add_permission = has_view_permission
    has_change_permission = has_view_permission
    has_delete_permission = has_view_permission


for model in (
    ClassroomAttempt, ClassroomQuiz, ClassroomRun, ClassroomVersion,
    NewsImage, PracticeImage, PracticeResult, Profile, RouteProgress,
):
    admin.site.register(model, PlatformDataAdmin)
