"""
MIT License

Copyright (c) 2025 Jobin Rezai

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

from enum import Enum, auto
from typing import Dict


class ServerResponseCode(Enum):
    """
    This is for knowing whether the client was able to contact the server
    successfully or not. It's not used for knowing whether a postgres query
    returned "ok" or "error". It's just for the client-to-server handshake part.
    """
    SUCCESS = auto()
    CONNECTION_ERROR = auto()
    UNKNOWN = auto()
    LICENSE_KEY_MISSING = auto()
    LICENSE_KEY_NOT_FOUND = auto()
    LICENSE_KEY_ASSOCIATION_MISMATCH = auto()
    LICENSE_KEY_IS_VALID = auto()
    NO_ACTION_SPECIFIED = auto()
    UNKNOWN_ACTION = "error-unknown_action"

    # Generic errors we can use for various use-cases.
    NOT_FOUND = auto()

    @classmethod
    def to_enum(cls, string_representation):
        try:

            # We may have a string like this:
            # ServerResponseCode.SUCCESS
            # But we can't convert that to an enum because of the first part 
            # (ServerResponseCode).
            
            # We only need the SUCCESS part, so just get the part 
            # after the period.
            if "." in string_representation:
                string_representation = string_representation.split(".")[1]

            return cls[string_representation]

        except KeyError as e:
            return cls.UNKNOWN
        
    @staticmethod
    def enum_to_str(dictionary_response: Dict) -> Dict:
        """
        Enumerate through the provided dictionary and convert any Enum values
        to its .name (str) representation.
        
        Purpose: when ServerResponseCode is used in Flask, we need to convert it
        to a string representation (.name) before we can convert it to a json
        and send it to the client in json format.
        
        That's why this function was built.
        """
        updated = {}
        for k, v in dictionary_response.items():
            if isinstance(v, Enum):
                v = v.name
                updated[k] = v
                
        # If we converted an enum to a str representaton, then update our response.
        if updated:
            dictionary_response = {**dictionary_response, **updated} 
    
        return dictionary_response
    
