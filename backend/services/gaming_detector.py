_FAST_RT_MS = 1500  # avg reaction time below this is suspicious


class GamingDetector:

    @staticmethod
    def check(choices: list[dict]) -> tuple[bool, str]:
        """Return (is_flagged, reason). Empty choices are not flagged."""
        if not choices:
            return False, ''

        avg_rt = sum(c.get('reactionTimeMs', 9999) for c in choices) / len(choices)
        if avg_rt < _FAST_RT_MS:
            return True, (
                f'Average reaction time {avg_rt:.0f}ms is below {_FAST_RT_MS}ms — suspicious'
            )

        return False, ''
