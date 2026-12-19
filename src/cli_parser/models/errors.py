

class NotEnoughArgs(Exception):

    def __init__(self, commands: list, pointer: int = 0):
        # TODO: Custom Error with Error message
        pass

class ArgumentExpected(Exception):

    def __init__(self, commands: list, pointer: int = 0):
        # TODO: Custom Error with Error message
        pass

class UnknownArgs(Exception):

    def __init__(self,  commands: list, pointer: int = 0):
        # TODO: Custom Error message
        pass
