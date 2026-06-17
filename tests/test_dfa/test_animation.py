"""Animation-centric DFA tests."""

import unittest
from unittest.mock import patch

import manim

from automata.fa.animation import (
    Animate,
    _DFAAnimation,
    _FAGraph,
    _ManimEdge,
    _ManimInput,
    _ManimNode,
)
from tests.optional import VISUAL_OK, VISUAL_SKIP_REASON
from tests.test_dfa.base import DFATestCase


@unittest.skipIf(not VISUAL_OK, VISUAL_SKIP_REASON)
class TestDFAAnimation(DFATestCase):
    """Ensure DFA animation internals are constructed correctly."""

    def test_animate_class(self) -> None:
        self.assertEqual(Animate.DEFAULT_COLOR, manim.WHITE)
        self.assertEqual(Animate.HIGHLIGHT_COLOR, manim.RED)

        # default_init
        dot_cls = Animate.default_init(manim.Dot)
        dot = dot_cls()
        self.assertEqual(dot.color, manim.WHITE)

        mock_mobject = manim.VMobject()
        fade_default = Animate.to_default_color(mock_mobject)
        self.assertIsInstance(fade_default, manim.FadeToColor)

        fade_highlight = Animate.highlight(mock_mobject)
        self.assertIsInstance(fade_highlight, manim.FadeToColor)

    def test_fagraph_init(self) -> None:
        fa_graph = _FAGraph(self.dfa)
        self.assertIsInstance(fa_graph.graph, manim.VDict)

        # Check states
        for state in self.dfa.states:
            self.assertIn(state, fa_graph.graph)
            self.assertIsInstance(fa_graph.graph[state], _ManimNode)

        # Check None node
        self.assertIn(None, fa_graph.graph)
        null_node = fa_graph.graph[None]
        self.assertIsInstance(null_node, _ManimNode)
        self.assertIsInstance(null_node.shape, manim.Dot)

        # Check transitions
        for src, trans in self.dfa.transitions.items():
            for dest in trans.values():
                self.assertIn((src, dest), fa_graph.graph)
                self.assertIsInstance(fa_graph.graph[(src, dest)], _ManimEdge)

    def test_manim_node_shapes(self) -> None:
        fa_graph = _FAGraph(self.dfa)

        # Non-final state (circle)
        non_final_state = list(self.dfa.states - self.dfa.final_states)[0]
        node = fa_graph.graph[non_final_state]
        self.assertIsInstance(node.shape, manim.Circle)
        self.assertIsInstance(node.label, manim.Text)

        # Final state (doublecircle)
        final_state = list(self.dfa.final_states)[0]
        node = fa_graph.graph[final_state]
        self.assertIsInstance(node.shape, manim.VGroup)
        self.assertIsInstance(node.label, manim.Text)

    def test_manim_edge(self) -> None:
        fa_graph = _FAGraph(self.dfa)
        edge = fa_graph.graph[("q0", "q1")]
        self.assertIsInstance(edge, _ManimEdge)
        self.assertIsInstance(edge.edge, manim.VGroup)
        # DFA edges typically have labels
        self.assertIsInstance(edge.label, manim.Text)

    def test_manim_input(self) -> None:
        inp = _ManimInput("01")
        self.assertEqual(len(inp), 2)
        self.assertIsInstance(inp[0], manim.Text)
        self.assertEqual(inp[0].text, "0")

        # change_symbol
        anims = list(inp.change_symbol(0))
        self.assertEqual(len(anims), 1)
        self.assertIsInstance(anims[0], manim.FadeToColor)

        anims = list(inp.change_symbol(-1))
        self.assertEqual(len(anims), 0)

        # show_result
        anim = inp.show_result(True)
        self.assertIsInstance(anim, manim.Write)

        anim = inp.show_result(False)
        self.assertIsInstance(anim, manim.Write)

        # empty input
        inp_empty = _ManimInput("")
        anim = inp_empty.show_result(False)
        self.assertIsInstance(anim, manim.Write)

    def test_fagraph_methods(self) -> None:
        fa_graph = _FAGraph(self.dfa)

        # highlight_states
        anims = list(fa_graph.highlight_states(["q0"]))
        self.assertEqual(len(anims), 1)

        # highlight_states ignores None
        anims = list(fa_graph.highlight_states([None]))
        self.assertEqual(len(anims), 0)

        # change_states
        anims = list(fa_graph.change_states(["q0"], ["q1"]))
        self.assertEqual(len(anims), 2)

        # change_transitions
        anims = list(fa_graph.change_transitions([("q0", "q1")], [("q1", "q2")]))
        self.assertEqual(len(anims), 2)

        # change_transitions ignores None in dest of new_transitions
        anims = list(fa_graph.change_transitions([("q0", "q1")], [("q1", None)]))
        self.assertEqual(len(anims), 1)  # only the to_default_color

        # clean
        anims = list(fa_graph.clean([("q0", "q1")]))
        self.assertEqual(len(anims), 1)

        # clean ignores None in dest
        anims = list(fa_graph.clean([("q0", None)]))
        self.assertEqual(len(anims), 0)

    def test_dfa_animation_init(self) -> None:
        scene = _DFAAnimation(self.dfa, "01")
        self.assertIsInstance(scene.dfa_graph, _FAGraph)
        self.assertIsInstance(scene.input_symbols, _ManimInput)
        self.assertEqual(scene.input_str, "01")

    def test_dfa_animation_setup(self) -> None:
        scene = _DFAAnimation(self.dfa, "01")
        with patch.object(scene, "add") as mock_add:
            scene.setup()
            self.assertEqual(mock_add.call_count, 2)

    def test_dfa_animation_construct_accepted(self) -> None:
        scene = _DFAAnimation(self.dfa, "1")
        with (
            patch.object(scene, "play"),
            patch.object(scene, "wait"),
            patch.object(scene, "add"),
        ):
            scene.setup()
            scene.construct()

    def test_dfa_animation_construct_rejected(self) -> None:
        scene = _DFAAnimation(self.dfa, "0")
        with (
            patch.object(scene, "play"),
            patch.object(scene, "wait"),
            patch.object(scene, "add"),
        ):
            scene.setup()
            scene.construct()

    def test_dfa_animation_construct_partial_rejected(self) -> None:
        # Tests the branch where `next_state is None` in construct
        scene = _DFAAnimation(self.partial_dfa, "0")
        with (
            patch.object(scene, "play"),
            patch.object(scene, "wait"),
            patch.object(scene, "add"),
        ):
            scene.setup()
            scene.construct()

    def test_manim_node_invalid_shape(self) -> None:
        from unittest.mock import MagicMock

        mock_node = MagicMock()
        mock_node.name = "mock"
        mock_node.attr = {"shape": "box", "height": "10", "pos": "0,0"}
        with self.assertRaises(ValueError):
            _ManimNode(mock_node)
