class ServiceError(Exception):
    """Base class for expected service-layer failures."""


class ResourceNotFound(ServiceError):
    pass


class InvalidResourceData(ServiceError):
    pass


class ServiceConflict(ServiceError):
    pass
