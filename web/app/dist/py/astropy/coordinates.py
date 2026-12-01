def get_body_barycentric_posvel(*a, **k):
    raise NotImplementedError("Not available in the browser build; the survey uses the bundled JPL DE442 SPICE kernel instead.")


class solar_system_ephemeris:
    @staticmethod
    def set(*a, **k):
        raise NotImplementedError
