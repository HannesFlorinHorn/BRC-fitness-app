"""Translate models to JSON for the API (training/api.py). Only fields, no logic:
the logic stays in services.py and methode.py."""

from rest_framework import serializers

from .models import Session


class OpenSessionSerializer(serializers.ModelSerializer):
    """The running session, as the "In progress" card of the history shows it."""

    label = serializers.CharField(read_only=True)

    class Meta:
        model = Session
        fields = ["id", "date", "label", "is_deload"]
        read_only_fields = fields


class HistorySessionSerializer(OpenSessionSerializer):
    """A finished session in the history. The counts come from services.history()."""

    exercise_count = serializers.IntegerField(read_only=True)
    set_count = serializers.IntegerField(read_only=True)

    class Meta(OpenSessionSerializer.Meta):
        fields = OpenSessionSerializer.Meta.fields + ["exercise_count", "set_count"]
        read_only_fields = fields
