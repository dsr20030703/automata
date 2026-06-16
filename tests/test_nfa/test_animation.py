"""Animation tests for NFAs.

These tests check that the internal manim representation produced for an NFA is
arranged as expected. The scene is driven with ``play``/``wait`` stubbed out, so
no video is ever rendered.
"""

from __future__ import annotations

import unittest
from typing import Any, List, Tuple

from automata.fa.nfa import NFA
from tests.optional import ANIMATION_OK, ANIMATION_SKIP_REASON
from tests.test_nfa.base import NFATestCase

if ANIMATION_OK:
    import manim

    from automata.fa.animation import _NFAAnimation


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
class TestNFAAnimation(NFATestCase):
    """Drive ``_NFAAnimation`` end-to-end without rendering a video."""

    def _results(self, plays: List[Tuple[Any, ...]]) -> List[Any]:
        return [
            animation
            for call in plays
            for animation in call
            if isinstance(animation, manim.Write)
        ]

    def _assert_targets_real_mobjects(
        self, scene: "_NFAAnimation", plays: List[Tuple[Any, ...]]
    ) -> None:
        """Every color animation must target a real element of the scene."""
        allowed = {id(value) for value in scene.nfa_graph.graph.submob_dict.values()}
        allowed |= {id(symbol) for symbol in scene.input_symbols.submobjects}
        for call in plays:
            for animation in call:
                if isinstance(animation, manim.FadeToColor):
                    self.assertIn(id(animation.mobject), allowed)

    def test_animation_accept_with_lambda(self) -> None:
        """An accepted input animates the start arrow then a lambda closure."""
        scene = _NFAAnimation(self.nfa, "a")
        plays = _drive_scene(scene)

        # The first animation highlights the start arrow into the initial state.
        self.assertIs(
            plays[0][0].mobject,
            scene.nfa_graph.graph[None, self.nfa.initial_state],
        )

        results = self._results(plays)
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0].mobject.text.endswith("accept"))
        self._assert_targets_real_mobjects(scene, plays)

    def test_animation_reject_dead_end(self) -> None:
        """An input with no available transition stops and is rejected."""
        scene = _NFAAnimation(self.nfa, "b")
        plays = _drive_scene(scene)

        results = self._results(plays)
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0].mobject.text.endswith("reject"))
        self._assert_targets_real_mobjects(scene, plays)

    def test_animation_reject_non_final(self) -> None:
        """An input ending in a non-final state is rejected."""
        scene = _NFAAnimation(self.nfa, "ab")
        plays = _drive_scene(scene)

        results = self._results(plays)
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0].mobject.text.endswith("reject"))
        self._assert_targets_real_mobjects(scene, plays)

    def test_animation_initial_lambda_closure(self) -> None:
        """A lambda transition out of the initial state is animated first."""
        nfa = NFA(
            states={"q0", "q1"},
            input_symbols={"a"},
            transitions={"q0": {"": {"q1"}}, "q1": {"a": {"q1"}}},
            initial_state="q0",
            final_states={"q1"},
        )
        scene = _NFAAnimation(nfa, "a")
        plays = _drive_scene(scene)

        results = self._results(plays)
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0].mobject.text.endswith("accept"))
        self._assert_targets_real_mobjects(scene, plays)

    def test_animation_lambda_revisits_state(self) -> None:
        """A lambda closure that reaches an already-visited state is handled."""
        # ``q2`` is reachable from ``q0`` both directly and via ``q1``, so the
        # closure must skip ``q2`` the second time it is encountered.
        nfa = NFA(
            states={"q0", "q1", "q2"},
            input_symbols={"a"},
            transitions={"q0": {"": {"q1", "q2"}}, "q1": {"": {"q2"}}, "q2": {}},
            initial_state="q0",
            final_states={"q2"},
        )
        scene = _NFAAnimation(nfa, "")
        plays = _drive_scene(scene)

        results = self._results(plays)
        self.assertEqual(len(results), 1)
        self.assertTrue(results[0].mobject.text.endswith("accept"))
        self._assert_targets_real_mobjects(scene, plays)


if __name__ == "__main__":
    unittest.main()
