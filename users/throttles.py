
import hashlib
import re

from rest_framework.throttling import SimpleRateThrottle


class FifteenMinuteRateThrottle(SimpleRateThrottle):

    def parse_rate(self, rate):
        """
        Supports rates such as:
        3/15m
        5/15m
        """
        if rate is None:
            return None, None

        num_requests, period = rate.split('/')

        match = re.fullmatch(r'(\d+)([smhd])', period)

        if not match:
            raise ValueError(f"Invalid throttle rate: {rate}")

        multiplier = int(match.group(1))
        unit = match.group(2)

        duration_map = {
            's': 1,
            'm': 60,
            'h': 3600,
            'd': 86400,
        }

        duration = multiplier * duration_map[unit]

        return int(num_requests), duration


class ActivationEmailRateThrottle(FifteenMinuteRateThrottle):

    scope = 'activation_email'

    def get_cache_key(self, request, view):

        email = request.data.get('email', '')

        if not email:
            return None

        normalized_email = email.strip().lower()

        email_hash = hashlib.sha256(
            normalized_email.encode()
        ).hexdigest()

        return f'{self.scope}_{email_hash}'


class ActivationIPRateThrottle(FifteenMinuteRateThrottle):

    scope = 'activation_ip'

    def get_cache_key(self, request, view):

        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request),
        }
