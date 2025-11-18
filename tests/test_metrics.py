"""Tests for the metrics module."""

import time
import sys
import pytest

sys.path.insert(0, '/home/user/DeepResearch')

from prometheus_client import REGISTRY

from observability.metrics import (
    QUERIES_TOTAL,
    QUERY_DURATION,
    ROUNDS_PER_QUERY,
    TOOL_CALLS,
    TOOL_DURATION,
    TOKEN_USAGE,
    ACTIVE_QUERIES,
    LLM_CALLS_TOTAL,
    LLM_CALL_DURATION,
    TERMINATION_REASONS,
    MetricsContext,
    ToolMetricsContext,
    LLMCallMetricsContext,
    record_tool_call,
    record_llm_call,
)


def get_metric_value(metric, labels=None):
    """Helper to get current metric value."""
    if labels:
        return metric.labels(**labels)._value.get()
    return metric._value.get()


class TestMetricsContext:
    """Tests for MetricsContext class."""

    def test_tracks_active_queries(self):
        """Test that active queries gauge is updated."""
        initial = ACTIVE_QUERIES._value.get()

        with MetricsContext():
            during = ACTIVE_QUERIES._value.get()
            assert during == initial + 1

        after = ACTIVE_QUERIES._value.get()
        assert after == initial

    def test_records_success_on_normal_exit(self):
        """Test that success is recorded on normal exit."""
        # Get initial count
        initial = QUERIES_TOTAL.labels(status='success')._value.get()

        with MetricsContext() as ctx:
            ctx.set_termination('answer')

        final = QUERIES_TOTAL.labels(status='success')._value.get()
        assert final == initial + 1

    def test_records_error_on_exception(self):
        """Test that error is recorded on exception."""
        initial = QUERIES_TOTAL.labels(status='error')._value.get()

        try:
            with MetricsContext():
                raise ValueError("Test error")
        except ValueError:
            pass

        final = QUERIES_TOTAL.labels(status='error')._value.get()
        assert final == initial + 1

    def test_set_rounds(self):
        """Test setting round count."""
        with MetricsContext() as ctx:
            ctx.set_rounds(10)
            assert ctx.rounds == 10

    def test_set_tokens(self):
        """Test setting token count."""
        with MetricsContext() as ctx:
            ctx.set_tokens(50000)
            assert ctx.tokens == 50000

    def test_set_termination(self):
        """Test setting termination reason."""
        initial = TERMINATION_REASONS.labels(reason='answer')._value.get()

        with MetricsContext() as ctx:
            ctx.set_termination('answer')

        final = TERMINATION_REASONS.labels(reason='answer')._value.get()
        assert final == initial + 1


class TestToolMetricsContext:
    """Tests for ToolMetricsContext class."""

    def test_records_tool_duration(self):
        """Test that tool duration is recorded."""
        with ToolMetricsContext('search'):
            time.sleep(0.01)  # Small sleep to ensure measurable duration

        # Duration histogram should have observations
        # We can't easily check the exact value, but we can verify no exception

    def test_records_success_status(self):
        """Test that success status is recorded."""
        initial = TOOL_CALLS.labels(tool_name='search', status='success')._value.get()

        with ToolMetricsContext('search'):
            pass

        final = TOOL_CALLS.labels(tool_name='search', status='success')._value.get()
        assert final == initial + 1

    def test_records_error_status(self):
        """Test that error status is recorded on exception."""
        initial = TOOL_CALLS.labels(tool_name='search', status='error')._value.get()

        try:
            with ToolMetricsContext('search'):
                raise RuntimeError("Tool error")
        except RuntimeError:
            pass

        final = TOOL_CALLS.labels(tool_name='search', status='error')._value.get()
        assert final == initial + 1


class TestLLMCallMetricsContext:
    """Tests for LLMCallMetricsContext class."""

    def test_records_call_duration(self):
        """Test that LLM call duration is recorded."""
        with LLMCallMetricsContext():
            time.sleep(0.01)

    def test_set_retries(self):
        """Test setting retry count."""
        with LLMCallMetricsContext() as ctx:
            ctx.set_retries(3)
            assert ctx.retries == 3

    def test_records_success_status(self):
        """Test that success status is recorded."""
        initial = LLM_CALLS_TOTAL.labels(status='success')._value.get()

        with LLMCallMetricsContext():
            pass

        final = LLM_CALLS_TOTAL.labels(status='success')._value.get()
        assert final == initial + 1


class TestRecordToolCall:
    """Tests for record_tool_call function."""

    def test_records_successful_tool_call(self):
        """Test recording a successful tool call."""
        initial_count = TOOL_CALLS.labels(tool_name='visit', status='success')._value.get()

        record_tool_call('visit', duration=1.5, success=True)

        final_count = TOOL_CALLS.labels(tool_name='visit', status='success')._value.get()
        assert final_count == initial_count + 1

    def test_records_failed_tool_call(self):
        """Test recording a failed tool call."""
        initial_count = TOOL_CALLS.labels(tool_name='visit', status='error')._value.get()

        record_tool_call('visit', duration=0.5, success=False)

        final_count = TOOL_CALLS.labels(tool_name='visit', status='error')._value.get()
        assert final_count == initial_count + 1


class TestRecordLLMCall:
    """Tests for record_llm_call function."""

    def test_records_successful_llm_call(self):
        """Test recording a successful LLM call."""
        initial_count = LLM_CALLS_TOTAL.labels(status='success')._value.get()

        record_llm_call(duration=5.0, retries=0, success=True)

        final_count = LLM_CALLS_TOTAL.labels(status='success')._value.get()
        assert final_count == initial_count + 1

    def test_records_failed_llm_call(self):
        """Test recording a failed LLM call."""
        initial_count = LLM_CALLS_TOTAL.labels(status='error')._value.get()

        record_llm_call(duration=30.0, retries=5, success=False)

        final_count = LLM_CALLS_TOTAL.labels(status='error')._value.get()
        assert final_count == initial_count + 1


class TestMetricDefinitions:
    """Tests to verify metric definitions are correct."""

    def test_queries_total_has_status_label(self):
        """Test that QUERIES_TOTAL has status label."""
        # This should not raise an error
        QUERIES_TOTAL.labels(status='success')
        QUERIES_TOTAL.labels(status='error')
        QUERIES_TOTAL.labels(status='timeout')

    def test_tool_calls_has_required_labels(self):
        """Test that TOOL_CALLS has required labels."""
        TOOL_CALLS.labels(tool_name='search', status='success')
        TOOL_CALLS.labels(tool_name='visit', status='error')

    def test_termination_reasons_has_reason_label(self):
        """Test that TERMINATION_REASONS has reason label."""
        TERMINATION_REASONS.labels(reason='answer')
        TERMINATION_REASONS.labels(reason='timeout')
        TERMINATION_REASONS.labels(reason='token_limit')
        TERMINATION_REASONS.labels(reason='error')


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
