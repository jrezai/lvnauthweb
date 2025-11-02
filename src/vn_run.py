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


# Visual novel functions

from typing import Dict

try:
    from custom_vn import run_custom_script
except ModuleNotFoundError:
    print("Warning: Custom visual novel logic Python file not found ('custom_vn.py').\nTo write custom logic for your visual novel(s) using Python, create a file named: 'custom_vn.py'\nSee the template file: 'custom_vn.py.template' for an example. You can use that template file to make a 'custom_vn.py' file.")



def run_vn_script(vn_name: str,
                  license_key: str,
                  client_data: Dict,
                  database_data: Dict) -> str:
    """
    Run a specific Python script, depending on the visual novel name.
    Each visual novel should be in its own separate Python script file (.py)
    
    Arguments:
    
    - vn_name: the name of the visual novel name that the license key is for.
    This can be used to know which Python script to run.
    
    - license_key: the unique license key for the visual novel name (per user).
    
    - client_data: any additional data that was sent to us by a visual novel
    running in LVNAuth, such as the episode.
    
    - database_data: before this method is run, the remote request is passed
    through the database. If the database returned data, it will be available
    here as a dictionary.
    """
    
    try:
        
        # The episode name or episode number
        episode = client_data.get("Episode")
        
        # The action purpose (command) of the remote request.
        # This is specific to the visual novel. Example 'get score' or 
        # 'save answer'
        # Those are just examples; a command can be any action specified by the
        # visual novel author.
        command_name = client_data.get("RemoteCommand")
        
        # Specific data that was passed in to the <remote> command in LVNAuth.
        # Example:
        # <remote: get score, team name=blue team>
        # In the line above, 'get score' is the command name.
        # The specific data is {'Team Name':'blue team'} (as a Dict).
        vn_data = client_data.get("VisualNovelData")
        
        # If an LVNAuth was generated in plpgsql (PostgreSQL), then the dict key
        # "web_script" will contain a value. Otherwise, it will be None.
        # There are other useful keys in this dictionary too.
        lvnauth_script = database_data.get("web_script")
        
        return run_custom_script(vn_name=vn_name,
                          license_key=license_key,
                          episode=episode,
                          command_name=command_name,
                          web_script=lvnauth_script,
                          vn_data=vn_data)
        
    except NameError:
        # custom_vn.py or the run_custom_script method does not exist.
        return "error-custom_script_file_not_found"
                
    except Exception:
        return "error-script"
        
    else:
        # No exception has occurred.
        return lvnauth_script
