"""Tests for the tracing module."""

import sys
import pytest

sys.path.insert(0, '/home/user/DeepResearch')

from observability.tracing import (
    NoOpSpan,
    NoOpTracer,
    setup_tracing,
    get_tracer,
    is_tracing_enabled,
    span,
    add_span_attribute,
    add_span_event,
    OTEL_AVAILABLE,
)


class TestNoOpSpan:
    """Tests for NoOpSpan class."""

    def test_context_manager(self):
        """Test NoOpSpan works as context manager."""
        noop_span = NoOpSpan()

        with noop_span:
            pass  # Should not raise

    def test_set_attribute(self):
        """Test set_attribute is a no-op."""
        noop_span = NoOpSpan()
        # Should not raise
        noop_span.set_attribute('key', 'value')

    def test_set_status(self):
        """Test set_status is a no-op."""
        noop_span = NoOpSpan()
        noop_span.set_status(None)

    def test_record_exception(self):
        """Test record_exception is a no-op."""
        noop_span = NoOpSpan()
        noop_span.record_exception(ValueError("test"))

    def test_add_event(self):
        """Test add_event is a no-op."""
        noop_span = NoOpSpan()
        noop_span.add_event('test_event', {'key': 'value'})


class TestNoOpTracer:
    """Tests for NoOpTracer class."""

    def test_start_as_current_span(self):
        """Test start_as_current_span returns NoOpSpan."""
        tracer = NoOpTracer()

        with tracer.start_as_current_span('test') as current_span:
            assert isinstance(current_span, NoOpSpan)

    def test_start_span(self):
        """Test start_span returns NoOpSpan."""
        tracer = NoOpTracer()
        current_span = tracer.start_span('test')
        assert isinstance(current_span, NoOpSpan)


class TestGetTracer:
    """Tests for get_tracer function."""

    def test_returns_tracer(self):
        """Test that get_tracer returns a tracer instance."""
        tracer = get_tracer()
        # Should be either NoOpTracer or OpenTelemetry tracer
        assert tracer is not None

    def test_tracer_has_start_as_current_span(self):
        """Test that returned tracer has required method."""
        tracer = get_tracer()
        assert hasattr(tracer, 'start_as_current_span')


class TestSpanContextManager:
    """Tests for span context manager."""

    def test_span_works_without_otel(self):
        """Test span context manager works even without OpenTelemetry."""
        with span('test_span', key='value') as s:
            # Should work without raising
            pass

    def test_span_with_attributes(self):
        """Test span with attributes."""
        with span('test_span', query_id='abc', round=5):
            pass


class TestIsTracingEnabled:
    """Tests for is_tracing_enabled function."""

    def test_returns_boolean(self):
        """Test that is_tracing_enabled returns a boolean."""
        result = is_tracing_enabled()
        assert isinstance(result, bool)
        # Should match OTEL_AVAILABLE
        assert result == OTEL_AVAILABLE


class TestAddSpanAttribute:
    """Tests for add_span_attribute function."""

    def test_does_not_raise_without_span(self):
        """Test add_span_attribute doesn't raise when no span is active."""
        # Should not raise even without active span
        add_span_attribute('key', 'value')


class TestAddSpanEvent:
    """Tests for add_span_event function."""

    def test_does_not_raise_without_span(self):
        """Test add_span_event doesn't raise when no span is active."""
        # Should not raise even without active span
        add_span_event('test_event', {'key': 'value'})


class TestSetupTracing:
    """Tests for setup_tracing function."""

    def test_returns_tracer(self):
        """Test that setup_tracing returns a tracer."""
        tracer = setup_tracing(service_name='test-service')
        assert tracer is not None

    def test_tracer_can_create_spans(self):
        """Test that returned tracer can create spans."""
        tracer = setup_tracing(service_name='test-service')

        with tracer.start_as_current_span('test_span'):
            pass


class TestIntegration:
    """Integration tests for tracing module."""

    def test_nested_spans(self):
        """Test creating nested spans."""
        with span('parent') as parent:
            with span('child') as child:
                pass

    def test_span_with_exception(self):
        """Test span behavior with exceptions."""
        try:
            with span('error_span'):
                raise ValueError("Test error")
        except ValueError:
            pass  # Expected

    def test_multiple_attributes(self):
        """Test setting multiple attributes."""
        with span('multi_attr', a=1, b='two', c=3.0):
            add_span_attribute('d', True)


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
