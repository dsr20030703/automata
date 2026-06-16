"""Animation tests for DFAs.

These tests check that the internal manim representation produced for a DFA is
arranged as expected. The scene is driven with ``play``/``wait`` stubbed out, so
no video is ever rendered.
"""

from __future__ import annotations

import unittest
from typing import Any, List, Tuple

from automata.fa.fa import FA
from tests.optional import ANIMATION_OK, ANIMATION_SKIP_REASON
from tests.test_dfa.base import DFATestCase

if ANIMATION_OK:
    import manim

    from automata.base.animation import Animate
    from automata.fa.animation import _DFAAnimation, _FAGraph


def _drive_scene(scene: "manim.Scene") -> List[Tuple[Any, ...]]:
    """Run ``setup`` and ``construct`` with ``play``/``wait`` stubbed.

    Returns the list of argument tuples passed to each ``play`` call so that the
    animations can be inspected without rendering a video.
    """
    plays: List[Tuple[Any, ...]] = []

    def record(*args: Any, **kwargs: Any) -> None:
        plays.append(args)

    def noop(*args: Any, **kwargs: Any) -> None:
        return None

    scene.play = record  # type: ignore[method-assign]
    scene.wait = noop  # type: ignore[method-assign]
    scene.setup()
    scene.construct()
    return plays


@unittest.skipIf(not ANIMATION_OK, ANIMATION_SKIP_REASON)
class TestFAGraph(DFATestCase):
    """The shared ``_FAGraph`` wrapper used by both DFA and NFA animations."""

    def test_graph_keys(self) -> None:
        """The VDict is keyed by states, transitions and the nullnode."""
        fa_graph = _FAGraph(self.dfa)
        keys = set(fa_graph.graph.submob_dict.keys())
        node_keys = {key for key in keys if not isinstance(key, tuple)}
        edge_keys = {key for key in keys if isinstance(key, tuple)}

        self.assertEqual(node_keys, set(self.dfa.states) | {None})

        name_state = {FA._get_state_name(state): state for state in self.dfa.states}
        diagram = self.dfa.show_diagram()
        expected_edge_keys = {
            tuple(name_state.get(end) for end in (edge[0], edge[1]))
            for edge in diagram.edges()
        }
        self.assertEqual(edge_keys, expected_edge_keys)
        # The start arrow points from the nullnode (``None``) to the initial state.
        self.assertIn((None, self.dfa.initial_state), edge_keys)

    def test_highlight_states(self) -> None:
        """``highlight_states`` highlights each state, skipping ``None``."""
        fa_graph = _FAGraph(self.dfa)
        animations = list(fa_graph.highlight_states(["q0", "q1"]))
        self.assertEqual(len(animations), 2)
        self.assertEqual(
            {id(animation.mobject) for animation in animations},
            {id(fa_graph.graph["q0"]), id(fa_graph.graph["q1"])},
        )
        for animation in animations:
            self.assertEqual(animation.method_args[0], Animate.HIGHLIGHT_COLOR)

        # ``None`` (the nullnode) is skipped.
        self.assertEqual(len(list(fa_graph.highlight_states([None, "q0"]))), 1)

    def test_change_states(self) -> None:
        """``change_states`` resets the old state and highlights the new one."""
        fa_graph = _FAGraph(self.dfa)
        animations = list(fa_graph.change_states(["q0"], ["q1"]))
        self.assertEqual(len(animations), 2)
        self.assertIs(animations[0].mobject, fa_graph.graph["q0"])
        self.assertEqual(animations[0].method_args[0], Animate.DEFAULT_COLOR)
        self.assertIs(animations[1].mobject, fa_graph.graph["q1"])
        self.assertEqual(animations[1].method_args[0], Animate.HIGHLIGHT_COLOR)

    def test_change_transitions(self) -> None:
        """``change_transitions`` resets old edges and highlights new ones.

        Transitions whose head is ``None`` are skipped.
        """
        fa_graph = _FAGraph(self.dfa)
        animations = list(
            fa_graph.change_transitions([("q0", "q0")], [("q0", "q1"), (None, None)])
        )
        self.assertEqual(len(animations), 2)
        self.assertIs(animations[0].mobject, fa_graph.graph[("q0", "q0")])
        self.assertEqual(animations[0].method_args[0], Animate.DEFAULT_COLOR)
        self.assertIs(animations[1].mobject, fa_graph.graph[("q0", "q1")])
        self.assertEqual(animations[1].method_args[0], Animate.HIGHLIGHT_COLOR)

    def test_clean(self) -> None:
        """``clean`` resets each transition, skipping those with a ``None`` head."""
        fa_graph = _FAGraph(self.dfa)
        animations = list(fa_graph.clean([("q0", "q1"), (None, None)]))
        self.assertEqual(len(animations), 1)
        self.assertIs(animations[0].mobject, fa_graph.graph[("q0", "q1")])
        self.assertEqual(animations[0].method_args[0], Animate.DEFAULT_COLOR)


@unittest.skipIf(not ANIMATION_OK, ANIMATION_SKIP_REASON)
class TestDFAAnimation(DFATestCase):
    """Drive ``_DFAAnimation`` end-to-end without rendering a video."""

    def _assert_targets_real_mobjects(
        self, scene: "_DFAAnimation", plays: List[Tuple[Any, ...]]
    ) -> None:
        """Every color animation must target a real element of the scene."""
        allowed = {id(value) for value in scene.dfa_graph.graph.submob_dict.values()}
        allowed |= {id(symbol) for symbol in scene.input_symbols.submobjects}
        for call in plays:
            for animation in call:
                if isinstance(animation, manim.FadeToColor):
                    self.assertIn(id(animation.mobject), allowed)

    def test_animation_accept(self) -> None:
        """An accepted input ends by writing the ``accept`` result."""
        input_str = "111"
        scene = _DFAAnimation(self.dfa, input_str)
        plays = _drive_scene(scene)

        # Two plays per yielded state (len + 1 states), plus a final result play.
        self.assertEqual(len(plays), 2 * len(input_str) + 3)

        writes = [
            animation
            for call in plays
            for animation in call
            if isinstance(animation, manim.Write)
        ]
        self.assertEqual(len(writes), 1)
        self.assertTrue(writes[0].mobject.text.endswith("accept"))
        self._assert_targets_real_mobjects(scene, plays)

    def test_animation_reject(self) -> None:
        """A rejected input ends by writing the ``reject`` result."""
        input_str = "0"
        scene = _DFAAnimation(self.dfa, input_str)
        plays = _drive_scene(scene)

        writes = [
            animation
            for call in plays
            for animation in call
            if isinstance(animation, manim.Write)
        ]
        self.assertEqual(len(writes), 1)
        self.assertTrue(writes[0].mobject.text.endswith("reject"))
        self._assert_targets_real_mobjects(scene, plays)

    def test_animation_partial_rejection(self) -> None:
        """A partial DFA that steps into ``None`` is rejected mid-read."""
        scene = _DFAAnimation(self.partial_dfa, "0")
        plays = _drive_scene(scene)

        writes = [
            animation
            for call in plays
            for animation in call
            if isinstance(animation, manim.Write)
        ]
        self.assertEqual(len(writes), 1)
        self.assertTrue(writes[0].mobject.text.endswith("reject"))


if __name__ == "__main__":
    unittest.main()
