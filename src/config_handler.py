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

from configparser import ConfigParser, NoSectionError
from pathlib import Path
from typing import Tuple


class ConfigHandler:
    
    def __init__(self):
        self.config_default = """[DBCONNECTION]
host=localhost
port=5432
database=lvnauthweb
user=webapi
password=

[WEBSERVER]
port=8443

[WEBSERVER]
host = 0.0.0.0
port = 8443
"""     
        
        # Make sure the config file exists, because that's where
        # the credentials for postgres are stored.
        self.config_file_path = Path("lvnauthweb.config")
        if not self.config_file_path.exists:
            raise FileNotFoundError("lvnauthweb.config not found. Initialize the config file from lvnauthweb shell.")
        
        self.config = ConfigParser()
        self.config.read(self.config_file_path)
        
    def set_value(self, section: str, option: str, value: str):
        """
        Update a value in the config file.
        """
        self.config.set(section, option, value)
        
    def get_value(self, section: str, option: str) -> str:
        """
        Get a value from the config file.
        """
        
        try:

            return self.config.get(section, option)
            
        except NoSectionError:
            print(f"Cannot find the section '{section}' section in the config file: {self.config_file_path}")        
        
    def save_config_file(self):
        """
        Save the config settings to a file.
        """
        
        with open(self.config_file_path, "w") as config_file:
            self.config.write(config_file)
            
        print("Saved config changes.")

    def _get_web_server_info(self) -> Tuple | None:
        """
        Get the web server host address and port number from the config file.
        """
        
        try:
            section = "WEBSERVER"
            host = self.get_value(section, "host")
            port = self.get_value(section, "port")
            
            web_info = (host, port)
        except NoSectionError:
            print(f"Cannot find the 'WEBSERVER' section in the config file: {self.config_file_path}")
            
            overwrite = input("Would you like to create a new config file? (y/n): ")
            if overwrite.lower() == "y":
            
                # Either the config file doesn't exist, or it's been cleared, 
                # or the WEBSERVER section is missing.
                # Initialize a new config file.
                self._create_new_config_file()
                
                print("Config file initialized.")
                print("To configure the web server, type webconfig")
            
            return
        
        return web_info
       
    def _get_db_connection_credentials(self) -> Tuple | None:
        """
        Get the credentials used for connecting to PostgreSQL.
        """
        
        try:
            connection_section = "DBCONNECTION"
            host = self.get_value(connection_section, "host")
            port = self.get_value(connection_section, "port")
            database = self.config.get(connection_section, "database")
            user = self.config.get(connection_section, "user")
            password = self.get_value(connection_section, "password")
            
            credentials = (host, port, database, user, password)
        except NoSectionError:
            print(f"Cannot find the 'DBCONNECTION' section in the config file: {self.config_file_path}")
            
            overwrite = input("Would you like to create a new config file? (y/n): ")
            if overwrite.lower() == "y":
            
                # Either the config file doesn't exist, or it's been cleared, 
                # or the DBCONNECTION section is missing.
                # Initialize a new config file.
                self._create_new_config_file()
                
                print("Config file initialized.")
                print("To configure the connection, type dbconfig")
            
            return
        
        return credentials

    def _create_new_config_file(self):
        """
        Create a new config file and populate the default values.
        Overwrite the existing config file if it exists.
        """
        
        # re-populate the config file with default settings.
        with open(self.config_file_path, "w") as config_file:
            config_file.write(self.config_default)
            
        # Reload the config parser.
        self.config.read(self.config_file_path)        