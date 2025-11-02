#!/usr/bin/python3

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

import cmd
import getpass
import uuid
from database_handler import SQLConnectionManager, QueryResultStatus, QueryData
from typing import Dict
from config_handler import ConfigHandler


"""
- Configures the database connection file so that Flask knows which address
to connect to to get data from PostgreSQL.

- Other things that you can do with this shell is:
1) Add visual novel product name

2) View a list of visual novels

3) Add a new license key for an existing visual novel. The license key
must be supplied, it's not auto-generated.

4) Search for a license key and get the last payment date for it
and the status of the license. From here, the option to delete, deactivate,
activate the license key are available as well.
"""
class LVNAuthWebShell(cmd.Cmd):
    
    intro = "Welcome to LVNAuthWeb dbshell v0.1.   Type help or ? to list commands.\n"
    prompt = "(lvnauthweb) "
    file = None
    
    
    def __init__(self):
        super().__init__()
        
        self.config = ConfigHandler()
    
        # Get the database credentials from the config file.
        host, port, dbname, user, password =\
            self.config._get_db_connection_credentials()
    
        # Set the db connection info for the class so it can be accessed
        # from any instance.
        SQLConnectionManager.db_info = \
            fr"host={host} port={port} dbname={dbname} user={user} password={password}"        
        
        self.db_handler = SQLConnectionManager()
        
    def do_dbtest(self, arg):
        """Test the connection to the database."""
        
        result = self.db_handler.run_query("SELECT vn_name FROM visual_novel.vn;")
        
        if isinstance(result, tuple) and result[0] == QueryResultStatus.SUCCESS:
            print("\N{check mark} PostgreSQL connection was successful.")
        else:
            print(f"Connection to PostgreSQL failed: {result}")
            
    def do_dbversion(self, arg):
        """Show the version of PostgreSQL and the version of LVNAuthWeb."""
        
        data: QueryData
        result, data = self.db_handler.run_query("SELECT visual_novel.get_lvnauthweb_version() AS v_result;")
        
        if result == QueryResultStatus.SUCCESS:
            
            version_info = data.get_result()
            if version_info.startswith("ok-"):
                
                version_info = version_info[3:]
                
                print(f"\t{version_info}")
                
            else:
                print(f"Error - could not get the version info.")

        else:
            print(f"Command failed: {data}")
            
    def do_webhooktokenadd(self, arg):
        """
        Add a new webhook token to the database.
        This is needed for getting payment notifications from Ko-fi.
        Usage: webhooktokenadd (without any arguments/parameters).
        You will be prompted for the website name and token.
        """

        website_name = input("Enter the website name to receive payment notifications from (example: Ko-fi): ").strip()
        if not website_name:
            print("No website name provided, aborting.")
            return

        token = input("Enter the token that the website has issued to you for webhooks: ").strip()
        if not token:
            print("No token provided, aborting.")
            return
        
        parameters = {"arg_website_name": website_name,
                      "arg_token": token}        
        
        data: QueryData
        result, data = self.db_handler.run_query("SELECT license.webhook_token_add(%(arg_website_name)s, %(arg_token)s) AS v_result;", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result() == "ok":
                print(f"\N{check mark} Token added successfully.")
                
            elif data.get_result() == "error-website_name_too_long":
                print(f"The website name is too long.")
                
            elif data.get_result() == "error-token_too_long":
                print(f"The token is too long.")
                
            elif data.get_result() == "error-website_token_already_exists":
                print("The provided website and token already exist.")
        else:
            print(f"Command failed: {data}")
            
    def do_webhooktokendelete(self, arg):
        """
        Delete an existing webhook token from the database.
        Usage: webhooktokendelete <token>
        """

        if not arg:
            print("No token was provided.")
            return
        
        parameters = {"arg_token": arg}        
        
        data: QueryData
        result, data = self.db_handler.run_query("SELECT license.webhook_token_delete(%(arg_token)s) AS v_result;", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result() == "ok":
                print(f"\N{check mark} Token deleted successfully.")
                
            elif data.get_result() == "error-token_not_found":
                print(f"The provided token was not found.")

        else:
            print(f"Command failed: {data}")
            
    def do_webhooktokenlist(self, arg):
        """
        Get a list of webhook tokens.
        Usage: webhooktokenlist (no arguments)
        """

        
        data: QueryData
        result, data = self.db_handler.run_query("SELECT website_name, token FROM license.webhook_token;")
        
        if result == QueryResultStatus.SUCCESS:
            if not data:
                print("No tokens to display.")
            else:
                all_rows = data.get_all_data()
                for idx, row in enumerate(all_rows):
                    print(f'{idx + 1}. {row.get("website_name")} -- {row.get("token")}')

        else:
            print(f"Command failed: {data}")
            
    def do_vnadd(self, arg):
        """
        Add a new visual novel to the database.
        Usage: vnadd <visual novel name>"
        """

        if not arg:
            print("Missing a visual novel name. Syntax: vnadd <visual novel name>")
            return

        v_result = None
        parameters = {"vn_name": arg,
                      "v_result": v_result}        
        
        data: QueryData
        result, data = self.db_handler.run_query("CALL visual_novel.add_visual_novel(%(vn_name)s, %(v_result)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result() == "ok":
                print(f"\N{check mark} '{arg}' added successfully.")
                
            elif data.get_result() == "error-name_already_exists":
                print(f"'{arg}' already exists.")
        else:
            print(f"Command failed: {data}")
            
    def do_vnrename(self, arg):
        """
        Rename an existing visual novel name.
        Usage: vnrename (without any arguments/parameters).
        You will be prompted for the old visual novel name and the new
        visual novel name.
        """

        vn_old_name = input("Enter the visual novel you want to rename: ").strip()
        
        if not vn_old_name:
            print("No visual novel name specified. Aborting.")
            return
        
        vn_new_name = input("Enter the new name: ").strip()
        
        if not vn_new_name:
            print("No new visual novel name specified. Aborting.")
            return
        
        # Make sure the old and new names are not the same name and casing.
        if vn_old_name == vn_new_name:
            print("The old name and new name are identical; there is nothing to rename. Aborting.")
            return

        v_result = None
        parameters = {"vn_old_name": vn_old_name,
                      "vn_new_name": vn_new_name,
                      "v_result": v_result,}        
        
        data: QueryData
        result, data = self.db_handler.run_query("CALL visual_novel.rename_visual_novel(%(vn_old_name)s, %(vn_new_name)s, %(v_result)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result() == "ok":
                print(f"\N{check mark} 'renamed '{vn_old_name}' to '{vn_new_name}' successfully.")
                
            elif data.get_result() == "error-old_vn_name_not_found":
                print(f"'{vn_old_name}' was not found.")
                
            elif data.get_result() == "error-new_vn_name_already_exists":
                print(f"The visual novel, '{vn_new_name}', already exists.")
        else:
            print(f"Command failed: {data}")

    def do_saveslotcreate(self, arg):
        """
        Create a new save slot key. This needs to be done before being able
        to save a value in a visual novel.
        Usage: saveslotcreate (without any arguments/parameters).
        You will be prompted for the visual novel name and save slot name.
        
        A save slot is tied to a visual novel (vn_id).
        """

        
        vn_name =\
            input("Enter a visual novel name to create a save slot for: ").strip()
        if not vn_name:
            print("No visual novel name provided. Aborting.")
            return
        
        save_slot_name = input("Save slot name (example: decision1): ").strip()
        if not save_slot_name:
            print("No save slot name provided. Aborting.")
            return
        
        v_result = None
        
        parameters = {"vn_name": vn_name,
                      "save_slot_name": save_slot_name,
                      "v_result": v_result,}
        
        data: QueryData
        result, data = self.db_handler.run_query("CALL save_data.create_save_slot(%(save_slot_name)s, %(vn_name)s, %(v_result)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result() == "ok":
                print(f"\N{check mark} Created save slot '{save_slot_name}' for visual novel '{vn_name}'.")
                
            elif data.get_result() == "error-save_key_not_specified":
                print("Save slot key name not provided.")
                
            elif data.get_result() == "error-vn_name_not_specified":
                print("Visual novel name not provided.")
                
            elif data.get_result() == "error-vn_name_not_found":
                print(f"Visual novel, '{vn_name}', was not found.")
                
            elif data.get_result() == "error-save_key_already_exists_for_vn":
                print(f"The save slot key, '{save_slot_name}', already exists for visual novel '{vn_name}'.")
        else:
            print(f"Command failed: {data}")
            
    def do_saveslotdelete(self, arg):
        """
        Delete an existing save slot key.
        Usage: saveslotdelete (without any arguments/parameters).
        You will be prompted for the visual novel name and save slot name.
        """

        vn_name =\
            input("Enter the visual novel name the save slot is associated with: ").strip()
        if not vn_name:
            print("No visual novel name provided. Aborting.")
            return
        
        save_slot_name = input("Save slot name (example: decision1): ").strip()
        if not save_slot_name:
            print("No save slot name provided. Aborting.")
            return
        
        # Confirm with the user
        
        proceed = False
        while answer := input(f"Delete save slot '{save_slot_name}' for visual novel '{vn_name}'? y/n: ").strip().lower():

            if answer == "n":
                print("Cancelled. No save slot was deleted.")
                break
            
            elif answer != "y":
                print("Invalid response. Use only 'y' or 'n' (without the quotes).")
                continue
            
            else:
                proceed = True
                break
        
        if not proceed:
            return
        
        v_result = None
        
        parameters = {"vn_name": vn_name,
                      "save_slot_name": save_slot_name,
                      "v_result": v_result,}
        
        data: QueryData
        result, data = self.db_handler.run_query("CALL save_data.delete_save_slot(%(save_slot_name)s, %(vn_name)s, %(v_result)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result() == "ok":
                print(f"\N{check mark} Deleted save slot '{save_slot_name}' for visual novel '{vn_name}'.")
                
            elif data.get_result() == "error-save_key_not_specified":
                print("Save slot key name not provided.")
                
            elif data.get_result() == "error-vn_name_not_specified":
                print("Visual novel name not provided.")
                
            elif data.get_result() == "error-vn_name_not_found":
                print(f"Visual novel, '{vn_name}', was not found.")
                
            elif data.get_result() == "error-save_key_not_found":
                print(f"The save slot key, '{save_slot_name}', was not found.")
        else:
            print(f"Command failed: {data}")

    def do_saveslotrename(self, arg):
        """
        Rename an existing save slot key to a new unique name.
        Usage: saveslotrename (without any arguments/parameters).
        You will be prompted for the visual novel name and save slot name.
        """

        
        vn_name =\
            input("Enter the visual novel name to rename a save slot for: ").strip()
        if not vn_name:
            print("No visual novel name provided. Aborting.")
            return
        
        old_save_slot_name = input("Old save slot name: ").strip()
        if not old_save_slot_name:
            print("No save slot name provided. Aborting.")
            return
        
        new_save_slot_name = input("New save slot name: ").strip()
        if not new_save_slot_name:
            print("No new save slot name provided. Aborting.")
            return
        
        # Is the new name and old name the same? return
        if old_save_slot_name == new_save_slot_name:
            print("The old save slot name and the new name are the same. Aborting.")
            return
        
        v_result = None
        
        parameters = {"old_save_slot_name": old_save_slot_name,
                      "new_save_slot_name": new_save_slot_name,
                      "vn_name": vn_name,
                      "v_result": v_result,}
        
        data: QueryData
        result, data = self.db_handler.run_query("CALL save_data.rename_save_slot(%(old_save_slot_name)s, %(new_save_slot_name)s, %(vn_name)s, %(v_result)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result() == "ok":
                print(f"\N{check mark} Save slot '{old_save_slot_name}' renamed to '{new_save_slot_name}' for visual novel '{vn_name}'.")
                
            elif data.get_result() == "error-old_save_key_not_specified":
                print("Old save slot key name not provided.")
                
            elif data.get_result() == "error-new_save_key_not_specified":
                print("New save slot key name not provided.")
                
            elif data.get_result() == "error-vn_name_not_specified":
                print("Visual novel name not provided.")
                
            elif data.get_result() == "error-vn_name_not_found":
                print(f"Visual novel, '{vn_name}', was not found.")
                
            elif data.get_result() == "error-old_save_key_not_found":
                print(f"Old save slot key, '{old_save_slot_name}', was not found.")
                
            elif data.get_result() == "error-save_key_already_exists_for_vn":
                print(f"The save slot key, '{new_save_slot_name}' already exists for visual novel '{vn_name}'.")
        else:
            print(f"Command failed: {data}")        
            
    def do_saveslotlist(self, arg):
        """
        Get a list of all save key slots for all visual novels
        in the database.
        Usage: saveslotlist (without any arguments/parameters).
        """
        
        data: QueryData
        result, data = self.db_handler.run_query("SELECT * FROM save_data.view_all_save_slots;")
        
        if result == QueryResultStatus.SUCCESS:
            
            if not data:
                print(f"There are currently no save slots. To create one, use the command: saveslotcreate")
                return            
            
            # Example:
            # [{'save_key_name': 'favpet', 'vn_name': 'Theo'}]
            all_rows = data.get_all_data()
            
            # Print the visual novel name, followed by the save slot key name.
            row: Dict
            for row in all_rows:
                save_key_name = row.get("save_key_name")
                vn_name = row.get("vn_name")
                
                print(f"\t({vn_name}): {save_key_name}")
                
            print(f"## Total save slot keys: {len(all_rows)} ##")
            
        else:
            print(f"Command failed: {data}")
          
    def do_licenselookup(self, arg):
        """
        Show information about a license key, such as when it was initially
        added and when it will expire.
        Usage: licenselookup <license key here>
        """
        if not arg:
            print("No license key provided. Aborting.")
            return
        
        parameters = {"license_key": arg}        
        
        # Lookup the license.
        
        data: QueryData
        result, data = self.db_handler.run_query("SELECT * FROM license.view_license_details WHERE license_key::text = %(license_key)s;", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            
            if not data:
                print("\tLicense key not found.")
                return
            
            row: Dict
            for row in data.get_all_data():
                
                issued_date = row.get("issued_at")
                is_locked = row.get("is_locked")
                balance_satisified = row.get("balance_satisfied")
                billing_cycle = row.get("billing_cycle")
                license_due_days = row.get("license_due_days")
                license_key = row.get("license_key")
                num_of_episodes = row.get("num_of_episodes")
                package_name = row.get("package_name")
                vn_names = row.get("vn_names")
                
                
                # Confirm with the user whether they want to continue
                # to delete the license key.
                print("\N{Modifier Letter Right Arrowhead} License key found.")
                print(f"\tLicense key: {license_key}")
                print("\tAssociated with package:", package_name)
                print("\tIssued date:", issued_date)
                if is_locked:
                    print("\t*Locked*")
                else:
                    print("\tNot locked")
                print("\tBalance satisfied:", balance_satisified)
                print("\tVisual novels:", vn_names)
                print(f"\tNumber of episodes: {num_of_episodes}")
                print(f"\tBilling cycle: {billing_cycle}")
                print(f"\tNext payment due in: {license_due_days}")
               
            
    def do_packagebilling(self, arg):
        """
        Change the billing cycle for an existing package.
        The options are: monthly and no charge
        Usage: packagebilling (without any arguments/parameters).
        You will be prompted for the package name and billing cycle.
        """
        package_name = input("Package name: ")
        if not package_name:
            print("No package name provided. Aborting.")
            return
        
        decision_number = input("Billing cycle for the package (choose a number):\n1. Monthly\n2. No charge\nNumber: ").strip()
        decision_map = {"1": "monthly",
                        "2": "no_charge"}
                     
        
        billing_cycle = decision_map.get(decision_number)
        if not billing_cycle:
            print("Invalid billing decision")
            return

        v_result = None
        parameters = {"package_name": package_name,
                      "billing_cycle": billing_cycle,
                      "v_result": v_result}        
        
        data: QueryData
        result, data = self.db_handler.run_query("CALL license.change_package_billing_cycle(%(package_name)s, %(billing_cycle)s, %(v_result)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result() == "ok":
                print(f"\N{check mark} Package '{package_name}' had its billing cycle updated to '{billing_cycle}'.")
                
            elif data.get_result() == "error-no_package_name_provided":
                print("Package name not provided.")
                
            elif data.get_result() == "error-package_not_found":
                print(f"Package name '{package_name}' was not found.")
        else:
            print(f"Command failed: {data}")
             
    def do_licenseorphans(self, arg):
        """
        List licenses that are not associated with a package.
        Licenses will get orphaned if a package gets deleted.
        Usage: licenseorphans (without any arguments/parameters).
        """

          

        data: QueryData
        result, data = self.db_handler.run_query("SELECT * FROM license.view_orphaned_licenses;")
        
        if result == QueryResultStatus.SUCCESS:
            
            all_rows = data.get_all_data()
            
            for index, row in enumerate(all_rows):
                license_key = data.get_value(row_index=index, column_name="license_key")
                license_type = data.get_value(row_index=index, column_name="license_type")
                
                creation_date = data.get_value(row_index=index, column_name="creation_date")
                
                last_payment_amount = data.get_value(row_index=index, column_name="last_payment_amount")
                
                last_payment_date = data.get_value(row_index=index, column_name="last_payment_date")
                
                
                print("-" * 25)
                
                print("License key:", license_key)
                print("License type:", license_type)
                print("Creation date:", creation_date)
                print("Last payment amount:", last_payment_amount)
                print("Last payment date:", last_payment_date)
                
                print("-" * 25)
                
        else:
            print(f"Command failed: {data}")
 
    def do_packagedelete(self, arg):
        """
        Delete an existing package.
        Any licenses associated with the package will be orphaned, meaning
        the licenses will no longer be associated with any packages.
        Usage: packagedelete (without any arguments/parameters).
        You will be prompted for the package name that you want to delete.
        """
        package_name = input("Package name to delete: ")
        if not package_name:
            print("No package name provided. Aborting.")
            return

        v_result = None
        parameters = {"package_name": package_name,
                      "v_result": v_result}      
                    
        print("If there are any licenses associated with this package, those licenses will end up being orphaned, meaning they will no longer be associated with a package.")
        answer = input(f"Are you sure you want to delete the package, '{package_name}'? (y/n): ")
        if not answer:
            print("No answer provided, aborting. No package was deleted.")
            return
            
        answer = answer.strip()
            
        if answer.lower() == "n":
            print("Aborting.")
            return
            
        elif answer.lower() != "y":
            print("Invalid response. Aborting. No package was deleted.")
            return
        
        
        
        data: QueryData
        result, data = self.db_handler.run_query("CALL license.delete_package(%(package_name)s, %(v_result)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result().startswith("ok-"):
                
                # ok-license_count-package name that was deleted
                # Example: ok-87-Theo
                
                split_data = data.get_result().split("-", 2)
                license_count, deleted_package_name = split_data[1:]
                
                print(f"\N{check mark} Package '{deleted_package_name}' was deleted. {license_count} licenses have been orphaned.")
                
            elif data.get_result() == "error-no_package_name_provided":
                print("Package name not provided.")
                
            elif data.get_result() == "error-package_not_found":
                print(f"Package name '{package_name}' was not found.")
        else:
            print(f"Command failed: {data}")

 
    def do_packagerename(self, arg):
        """
        Rename an existing package's name.
        Usage: packagerename (without any arguments/parameters).
        You will be prompted for the old package name and new package name.
        """
        old_package_name = input("Existing package name: ")
        if not old_package_name:
            print("No package name provided. Aborting.")
            return
            
        new_package_name = input("New package name: ")
        if not new_package_name:
            print("No new package name provided. Aborting.")
            return
        

        v_result = None
        parameters = {"old_package_name": old_package_name,
                      "new_package_name": new_package_name,
                      "v_result": v_result}        
        
        data: QueryData
        result, data = self.db_handler.run_query("CALL license.rename_package(%(old_package_name)s, %(new_package_name)s, %(v_result)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result().startswith("ok-"):
                print(f"\N{check mark} Package '{data.get_result()[3:]}' successfully renamed to '{new_package_name}'.")
                
            elif data.get_result() == "error-no_package_name_provided":
                print("Package name not provided.")
                
            elif data.get_result() == "error-no_new_package_name_provided":
                print("New package name not provided.")
                
            elif data.get_result() == "error-new_package_name_already_exists":
                print(f"Package name '{new_package_name}' already exists.")
                
            elif data.get_result() == "error-package_not_found":
                print(f"Package name '{old_package_name}' was not found.")
        else:
            print(f"Command failed: {data}")
            
    def do_packagetiername(self, arg):
        """
        Rename an existing package's online tier name.
        Usage: packagetiername (without any arguments/parameters).
        You will be prompted for the old tier name and new tier name.
        """
        old_tier_name = input("Existing online tier name: ")
        if not old_tier_name:
            print("No tier name provided. Aborting.")
            return
            
        new_tier_name = input("New tier name: ")
        if not new_tier_name:
            print("No new tier name provided. Aborting.")
            return
        

        v_result = None
        parameters = {"old_tier_name": old_tier_name,
                      "new_tier_name": new_tier_name,
                      "v_result": v_result}        
        
        data: QueryData
        result, data = self.db_handler.run_query("CALL license.rename_package_tier(%(old_tier_name)s, %(new_tier_name)s, %(v_result)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result().startswith("ok-"):
                print(f"\N{check mark} Tier '{data.get_result()[3:]}' successfully renamed to '{new_tier_name}'.")
                
            elif data.get_result() == "error-no_old_tier_name_provided":
                print("Old tier name not provided.")
                
            elif data.get_result() == "error-no_new_tier_name_provided":
                print("New tier name not provided.")
                
            elif data.get_result() == "error-new_tier_name_already_exists":
                print(f"Tier name '{new_tier_name}' already exists.")
                
            elif data.get_result() == "error-tier_not_found":
                print(f"Tier name '{old_tier_name}' was not found.")
        else:
            print(f"Command failed: {data}")

    def do_packagelist(self, arg):
        """
        Get a list of packages, including the billinb cycle and the visual novels
        associated with the packages.
        Usage: packagelist (without any arguments/parameters).
        """
        
        data: QueryData
        result, data = self.db_handler.run_query("SELECT * FROM license.view_package_list;")
        
        if result == QueryResultStatus.SUCCESS:
            if not data.tuple_rows:
                print("No packages were found.")
                
            else:
                print("-" * 10, f"Total packages: {len(data.tuple_rows)}", "-" * 10)
                for package_row in data.tuple_rows:
                    package_name, online_tier_name, billing_cycle, creation_date, vn_names = package_row

                    print(f"Package name: {package_name}")
                    print(f"Online tier name: {online_tier_name}")
                    print(f"Billing cycle: {billing_cycle.title()}")
                    print(f"Creation date: {creation_date}")
                    print(f"Visual novels in package: {vn_names}")
                    print("-" * 25)
                  

        else:
            print(f"Command failed: {data}")
        
    def do_packagecreate(self, arg):
        """
        Create a new empty package and choose the billing cycle for the package.
        The options are: monthly and no charge
        Usage: packagecreate (without any arguments/parameters).
        You will be prompted for the package name, tier name, billing cycle.
        """
        
        package_name = input("New package name: ")
        if not package_name:
            print("No package name provided. Aborting.")
            return
        
        tier_name = input(f"Tier name (the tier name on Ko-fi) [default: {package_name}]:")
        if not tier_name:
            tier_name = package_name
        
        decision_number = input("Billing cycle for the package (choose a number):\n1. Monthly\n2. No charge\nNumber: ").strip()
        decision_map = {"1": "monthly",
                        "2": "no_charge"}
                     
        
        billing_cycle = decision_map.get(decision_number)
        if not billing_cycle:
            print("Invalid billing decision")
            return

        parameters = {"package_name": package_name,
                      "billing_cycle": billing_cycle,
                      "online_tier_name": tier_name}        
        
        data: QueryData
        result, data = self.db_handler.run_query("SELECT license.add_package(%(package_name)s, %(online_tier_name)s, %(billing_cycle)s) AS v_result;", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            
            msg = data.get_result()
            
            if msg == "ok":
                print(f"\N{check mark} Package '{package_name}' created successfully.")
                
            elif msg == "error-no_package_name_provided":
                print("Package name not provided.")
                
            elif msg == "error-package_name_already_exists":
                print("That package name already exists.")
        else:
            print(f"Command failed: {data}")
            
    def do_packageaddvn(self, arg):
        """
        Add an existing visual novel to an existing package.
        Usage: packageaddvn (without any arguments/parameters).
        You will be prompted for the package name and visual novel name.
        """
        
        package_name = input("Package name (case-sensitive): ").strip()
        if not package_name:
            print("No package name provided. Aborting.")
            return
        
        vn_name = input(f"Which visual novel would you like to add to the package, '{package_name}'?: ").strip()
        if not vn_name:
            print("No visual novel name provided. Aborting.")
            return
        

        parameters = {"package_name": package_name,
                      "vn_name": vn_name}        
        
        data: QueryData
        result, data = self.db_handler.run_query("SELECT license.add_vn_to_package(%(vn_name)s, %(package_name)s) AS v_result;", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result() == "ok":
                print(f"\N{check mark} Visual novel '{vn_name}' was added to package '{package_name}'.")
                
            elif data.get_result() == "error-vn_name_not_found":
                print("Visual novel name not found.")
                
            elif data.get_result() == "error-package_name_not_found":
                print("Package name not found.")
                
            elif data.get_result() == "error-vn_already_part_of_package":
                print(f"'{vn_name}' is already part of the package, '{package_name}'.")
        else:
            print(f"Command failed: {data}")
            
    def do_packageremovevn(self, arg):
        """
        Remove an existing visual novel from an existing package.
        Usage: packageremovevn (without any arguments/parameters).
        You will be prompted for the package name and visual novel name.
        """
        
        package_name = input("Package name (case-sensitive): ").strip()
        if not package_name:
            print("No package name provided. Aborting.")
            return
        
        vn_name = input(f"Which visual novel would you like to remove from the package, '{package_name}'?: ").strip()
        if not vn_name:
            print("No visual novel name provided. Aborting.")
            return

        parameters = {"package_name": package_name,
                      "vn_name": vn_name}        
        
        data: QueryData
        result, data = self.db_handler.run_query("SELECT license.remove_vn_from_package(%(vn_name)s, %(package_name)s) AS v_result;", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result() == "ok":
                print(f"\N{check mark} Removed visual novel '{vn_name}' from package '{package_name}'.")
                
            elif data.get_result() == "error-vn_name_not_found":
                print("Visual novel name not found.")
                
            elif data.get_result() == "error-package_name_not_found":
                print("Package name not found.")
                
            elif data.get_result() == "error-vn_not_part_of_package":
                print(f"'{vn_name}' is not part of the package, '{package_name}'.")
        else:
            print(f"Command failed: {data}")
            
    def do_licenseadd(self, arg):
        """
        Add a new license key to an existing package.
        Usage: licenseadd (without any arguments/parameters).
        You will be prompted for the package name and license key.
        """
        
        package_name = input("Package name: ")
        if not package_name:
            print("No name provided. Aborting.")
            return
        
        license_key = input("Enter a new license key (leave blank to automatically generate a random license key): ")
        if not license_key:
            license_key = str(uuid.uuid4()).upper()

        v_result = None
        parameters = {"package_name": package_name,
                      "license_key": license_key,
                      "v_result": v_result}        
        
        data: QueryData
        result, data = self.db_handler.run_query("CALL license.add_license(%(package_name)s, %(license_key)s, %(v_result)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result().startswith("ok-"):
                print(f"Automatically generated key: {license_key}")
                print(f"\N{check mark} License key added successfully for package '{package_name}'.")
                
            elif data.get_result() == "error-package_name_not_provided":
                print("Package name not provided.")
                
            elif data.get_result() == "error-license_key_not_provided":
                print("License key not provided.")
                
            elif data.get_result() == "error-package_not_found":
                print(f"Package, '{package_name}', was not found.")
                
            elif data.get_result() == "error-unique_violation":
                print("That license key already exists.")
        else:
            print(f"Command failed: {data}")
            
    def do_licensedelete(self, arg):
        """
        Delete a license key. Usage: licensedelete <license key here>
        """
        
        if not arg:
            print("No license key provided. Aborting.")
            return
        
        v_result = None
        parameters = {"license_key": arg,
                      "v_result": v_result}        
        
        # Lookup the license first, to see which package the license belongs to, 
        # so we can confirm the deletion with the user.
        
        data: QueryData
        result, data = self.db_handler.run_query("CALL license.lookup_license(%(license_key)s, %(v_result)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_result().startswith("ok-"):
                # It will be followed by the name of the package.
                # Example: ok-Theo Package
                response = data.get_result()
                package_name = response.removeprefix("ok-")
                
                # Confirm with the user whether they want to continue
                # to delete the license key.
                if package_name:
                    print(f"\N{Modifier Letter Right Arrowhead} License key found - associated with package: '{package_name}'.")
                else:
                    # The license is not associated with a package (orphaned), which
                    # means the package that this license was associated with has
                    # likely been deleted.
                    print(f"\N{Modifier Letter Right Arrowhead} License key found. This license key is not associated with a package.")

                
                while (answer := input("Are you sure you want to delete this license key? (y/n) ").lower()) != "y":
                    if answer.lower() == "n":
                        print("Aborted. No license key was deleted.")
                        return
                    
                data: QueryData
                result, data = self.db_handler.run_query("CALL license.delete_license(%(license_key)s, %(v_result)s);", parameters)
                                
                if result == QueryResultStatus.SUCCESS:
                    if data.get_result() == "error-license_key_not_found":
                        print("The license key was not found.")
                    elif data.get_result() == "ok":
                        print("\N{check mark} License key deleted successfully.")
                    else:
                        print("Could not delete license key. An unknown error occurred.")
                
            elif data.get_result() == "error-license_key_not_found":
                print("The license key was not found.")

        else:
            print(f"Command failed: {data}")
            
    def do_vndelete(self, arg):
        """Delete a visual novel in the database."""

        if not arg:
            print("Missing a visual novel name. Syntax: deletevn visual novel name")
            return

        parameters = {"vn_name": arg}
    
        data: QueryData
        
        # Make sure the visual novel exists.
        result, data = self.db_handler.run_query("SELECT visual_novel.visual_novel_exists(%(vn_name)s);", parameters)
        if result == QueryResultStatus.SUCCESS:
            if not data.get_variable_value("visual_novel_exists"):
                print(f"'{arg}' was not found.")
                return
        else:
            print(f"Command failed: {data}")
            return
        
        # Confirm the deletion with the user.
        print(f"WARNING: This will delete the visual novel '{arg}' and all its save slots!")
        while (answer := input(f"Are you sure you want to delete the visual novel, '{arg}', and all its save slots? (y/n): ")).lower() != "y":
            if answer.lower() == "n":
                print("Cancelled deletion.")
                return

        # Attempt to delete the visual novel.
        result, data = self.db_handler.run_query("SELECT visual_novel.delete_visual_novel(%(vn_name)s);", parameters)
        
        if result == QueryResultStatus.SUCCESS:
            if data.get_variable_value("delete_visual_novel"):
                print(f"'{arg}' was deleted successfully.")
            else:
                print(f"'{arg}' was not found or could not be deleted.")
        else:
            print(f"Command failed: {data}")
            
    def do_vnlist(self, arg):
        """Lists all the visual novels in the database."""

        data: QueryData
        
        # Get a list of all visual novels
        result, data = self.db_handler.run_query("SELECT * FROM visual_novel.view_all_visual_novels;")
        if result == QueryResultStatus.SUCCESS:
            for counter, row in enumerate(data.get_all_data()):

                vn_name = row.get("vn_name")
                created_at = row.get("creation_date")
                print(f"{counter + 1}. {vn_name} - {created_at}")
                
        else:
            print(f"Command failed: {data}")
            return
        

    # ----- basic turtle commands -----
    
    def do_about(self, arg):
        """
        Display version info.
        """
        print("LVNAuthWeb v0.1 alpha (August 31, 2025)\nwww.lvnauth.org")
        print("-" * 25)
        print("This application is used for managing DRM, web responses, and saves for visual novels made with LVNAuth.")
    
    def do_dbconfig(self, arg):
        "Configure the database connection to PostgreSQL."
        
        credentials = self.config._get_db_connection_credentials()
        if not credentials:
            return
        
        host, port, database, user, password = credentials
        
        prompts = {"host": host,
                   "port": port,
                   "database": database,
                   "user name": user,
                   "password": password}

        config_dirty = False

        name: str
        for name, current_value in prompts.items():
            
            if current_value:
                if name == "password":
                    current_value = "*"
                    
                prompt = f"{name.capitalize()} ({current_value}) (to leave as-is, press Enter): "
            else:
                prompt = f"{name.capitalize()} (no current value): "
                
            if name == "password":
                new_value = getpass.getpass(prompt)
            else:
                new_value = input(prompt)
            
            if new_value:
                self.config.set_value("DBCONNECTION", name, new_value)
                config_dirty = True
                
        if config_dirty:
            self.config.save_config_file()
        else:
            print("No changes saved to config.")
            
    def do_webserverconfig(self, arg):
        "Configure the web server host address and port number."
        
        # Get the existing host address and port number.
        host_and_port = self.config._get_web_server_info()
        
        if not host_and_port:
            return
        
        host, port = host_and_port
        
        prompts = {"host": host,
                   "port": port}

        config_dirty = False

        name: str
        for name, current_value in prompts.items():
            
            if current_value:
                if name == "password":
                    current_value = "*"
                    
                prompt = f"{name.capitalize()} ({current_value}) (to leave as-is, press Enter): "
            else:
                prompt = f"{name.capitalize()} (no current value): "
                
          
            new_value = input(prompt)
            
            if new_value:
                self.config.set_value("WEBSERVER", name, new_value)
                config_dirty = True
                
        if config_dirty:
            self.config.save_config_file()
        else:
            print("No changes saved to config.")
            
    def do_exit(self, arg):
        "Exit lvnauthweb shell"
        print("Bye! Thank you for using LVNAuthWeb!")
        self.close()
        return True

    def close(self):
        if self.file:
            self.file.close()
            self.file = None

if __name__ == '__main__':
    LVNAuthWebShell().cmdloop()
