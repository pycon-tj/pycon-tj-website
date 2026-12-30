from django import forms

from apps.pages.photos import PortraitForm

from .models import Proposal


class ProposalForm(PortraitForm):
    class Meta:
        model = Proposal
        fields = [
            "title",
            "format",
            "language",
            "level",
            "audience",
            "abstract",
            "outline",
            "name",
            "email",
            "phone",
            "job",
            "bio",
            "photo",
            "first_time",
            "wants_mentor",
            "notes",
        ]
        widgets = {
            "photo": forms.FileInput(attrs={"accept": "image/jpeg,image/png,image/webp"}),
            "abstract": forms.Textarea(attrs={"rows": 5}),
            "outline": forms.Textarea(attrs={"rows": 4}),
            "bio": forms.Textarea(attrs={"rows": 3}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }
