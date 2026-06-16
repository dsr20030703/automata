"""Tests for the manim representation primitives in ``automata.base.animation``.

These tests only check that the internal manim representation is arranged as
expected (shapes, labels, colors and positions); they never render a video.
"""

from __future__ import annotations

import unittest

from automata.fa.dfa import DFA
from tests.optional import ANIMATION_OK, ANIMATION_SKIP_REASON

if ANIMATION_OK:
    import manim
    import pygraphviz as pgv

    from automata.base.animation import (
        _POINTS_IN_INCH,
        Animate,
        _ManimEdge,
        _ManimInput,
        _ManimNode,
    )


@unittest.skipIf(not ANIMATION_OK, ANIMATION_SKIP_REASON)
class TestAnimatePrimitives(unittest.TestCase):
    """Ensure the manim primitives mirror the underlying graphviz objects."""

    dfa: DFA
    graph: "pgv.AGraph"

    @classmethod
    def setUpClass(cls) -> None:
        # ``q0`` is a non-final (circle) state, ``q1`` is a final (doublecircle)
        # state, and the diagram additionally contains a ``point`` nullnode.
        cls.dfa = DFA(
            states={"q0", "q1"},
            input_symbols={"0", "1"},
            transitions={
                "q0": {"0": "q0", "1": "q1"},
                "q1": {"0": "q1", "1": "q1"},
            },
            initial_state="q0",
            final_states={"q1"},
        )
        cls.graph = cls.dfa.show_diagram()

    def _node(self, shape: str) -> "pgv.Node":
        """Return the first diagram node with the given graphviz shape."""
        for node in self.graph.nodes():
            if node.attr["shape"] == shape:
                return node
        raise AssertionError(f"No node with shape {shape!r} in diagram")

    def test_animate_default_init(self) -> None:
        """``default_init`` should bind the default color to the constructor."""
        dot = Animate.default_init(manim.Dot)()
        self.assertEqual(dot.get_color(), Animate.DEFAULT_COLOR)

    def test_animate_to_default_color(self) -> None:
        """``to_default_color`` fades the mobject to the default color."""
        mobject = manim.Dot()
        animation = Animate.to_default_color(mobject)
        self.assertIs(animation.mobject, mobject)
        self.assertEqual(animation.method_args[0], Animate.DEFAULT_COLOR)

    def test_animate_highlight(self) -> None:
        """``highlight`` fades the mobject to the highlight color."""
        mobject = manim.Dot()
        animation = Animate.highlight(mobject)
        self.assertIs(animation.mobject, mobject)
        self.assertEqual(animation.method_args[0], Animate.HIGHLIGHT_COLOR)

    def test_manim_node_point(self) -> None:
        """The nullnode (``point``) becomes a single ``Dot`` with no label."""
        node = self._node("point")
        manim_node = _ManimNode(node)
        self.assertEqual(len(manim_node.submobjects), 1)
        self.assertIsInstance(manim_node.shape, manim.Dot)
        self.assertIsNone(getattr(manim_node, "label", None))

        # Position is taken from the graphviz ``pos`` attribute (in points).
        x, y = (float(pt) / _POINTS_IN_INCH for pt in node.attr["pos"].split(","))
        self.assertAlmostEqual(manim_node.get_x(), x, places=5)
        self.assertAlmostEqual(manim_node.get_y(), y, places=5)

    def test_manim_node_circle(self) -> None:
        """A non-final state becomes a single ``Circle`` plus a text label."""
        node = self.graph.get_node("q0")
        self.assertEqual(node.attr["shape"], "circle")
        manim_node = _ManimNode(node)
        self.assertIsInstance(manim_node.shape, manim.Circle)
        self.assertIsNotNone(manim_node.label)
        assert manim_node.label is not None
        self.assertEqual(manim_node.label.text, "q0")

    def test_manim_node_doublecircle(self) -> None:
        """A final state becomes a ``VGroup`` of two circles plus a label."""
        node = self.graph.get_node("q1")
        self.assertEqual(node.attr["shape"], "doublecircle")
        manim_node = _ManimNode(node)
        self.assertIsInstance(manim_node.shape, manim.VGroup)
        self.assertEqual(len(manim_node.shape.submobjects), 2)
        self.assertIsNotNone(manim_node.label)
        assert manim_node.label is not None
        self.assertEqual(manim_node.label.text, "q1")

    def test_manim_node_invalid_shape(self) -> None:
        """An unsupported graphviz shape raises ``ValueError``."""
        bad_graph = pgv.AGraph()
        bad_graph.add_node("x", shape="square", height="0.5")
        with self.assertRaises(ValueError):
            _ManimNode(bad_graph.get_node("x"))

    def test_manim_edge_with_label(self) -> None:
        """A labelled transition becomes a spline plus a text label."""
        edge = next(edge for edge in self.graph.edges() if edge.attr["label"])
        manim_edge = _ManimEdge(edge)
        self.assertEqual(len(manim_edge.submobjects), 2)
        self.assertIsNotNone(manim_edge.label)
        assert manim_edge.label is not None
        self.assertEqual(manim_edge.label.text, edge.attr["label"])

        # The spline ends in an arrow head, preceded by cubic bezier curves.
        self.assertIsInstance(manim_edge.edge, manim.VGroup)
        self.assertIsInstance(manim_edge.edge.submobjects[-1], manim.Arrow)
        for curve in manim_edge.edge.submobjects[:-1]:
            self.assertIsInstance(curve, manim.CubicBezier)

    def test_manim_edge_without_label(self) -> None:
        """The nullnode edge has no label, so only the spline is present."""
        edge = next(edge for edge in self.graph.edges() if not edge.attr["label"])
        manim_edge = _ManimEdge(edge)
        self.assertEqual(len(manim_edge.submobjects), 1)
        self.assertIsNone(getattr(manim_edge, "label", None))

    def test_manim_input_characters(self) -> None:
        """Each character of the input becomes its own ``Text`` mobject."""
        manim_input = _ManimInput("ab")
        self.assertEqual(len(manim_input.submobjects), 2)
        self.assertEqual([char.text for char in manim_input.submobjects], ["a", "b"])

    def test_manim_input_change_symbol(self) -> None:
        """``change_symbol`` highlights the current symbol but skips index ``-1``."""
        manim_input = _ManimInput("ab")
        self.assertEqual(list(manim_input.change_symbol(-1)), [])

        animations = list(manim_input.change_symbol(0))
        self.assertEqual(len(animations), 1)
        self.assertIs(animations[0].mobject, manim_input[0])
        self.assertEqual(animations[0].method_args[0], Animate.HIGHLIGHT_COLOR)

    def test_manim_input_show_result_accept(self) -> None:
        """``show_result`` writes the accept text next to a non-empty input."""
        manim_input = _ManimInput("ab")
        animation = manim_input.show_result(True)
        self.assertIsInstance(animation, manim.Write)
        self.assertTrue(animation.mobject.text.endswith("accept"))

    def test_manim_input_show_result_reject_empty(self) -> None:
        """``show_result`` handles the empty input (no symbol to anchor to)."""
        manim_input = _ManimInput("")
        animation = manim_input.show_result(False)
        self.assertIsInstance(animation, manim.Write)
        self.assertTrue(animation.mobject.text.endswith("reject"))


if __name__ == "__main__":
    unittest.main()
