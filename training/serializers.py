"""Translate models to JSON for the API (training/api.py). Only fields, no logic:
the logic stays in services.py and methode.py."""

from rest_framework import serializers

from .models import ExerciseSet, Session, SessionExercise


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


class SetSerializer(serializers.ModelSerializer):
    # A number (62.5, 40), not text with trailing zeros ("62.50"). Weights
    # come in 2.5 kg steps, which JSON numbers hold exactly.
    weight_kg = serializers.DecimalField(max_digits=6, decimal_places=2, coerce_to_string=False, read_only=True)

    class Meta:
        model = ExerciseSet
        fields = ["number", "weight_kg", "reps"]
        read_only_fields = fields


class SessionExerciseSerializer(serializers.ModelSerializer):
    """An exercise as logged in one session. The id is the logged exercise's,
    not the catalog entry's (phase 4 saves sets, ticks and moves with it)."""

    name = serializers.CharField(source="exercise.name", read_only=True)
    category = serializers.CharField(source="exercise.category.name", read_only=True)
    tracking = serializers.CharField(source="exercise.tracking", read_only=True)
    sets = SetSerializer(many=True, read_only=True)

    class Meta:
        model = SessionExercise
        fields = ["id", "name", "category", "method", "tracking", "is_done", "sets"]
        read_only_fields = fields


class SessionDetailSerializer(OpenSessionSerializer):
    """One session, finished or still running, with its exercises and sets.
    Load it with services.load_details() first."""

    is_finished = serializers.BooleanField(read_only=True)
    exercises = SessionExerciseSerializer(many=True, read_only=True)

    class Meta(OpenSessionSerializer.Meta):
        fields = OpenSessionSerializer.Meta.fields + ["is_finished", "notes", "exercises"]
        read_only_fields = fields
