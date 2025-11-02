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

import json
from database_handler import SQLConnectionManager, QueryData, QueryResultStatus
from typing import Dict
from vn_run import run_vn_script
from enum import Enum


class PurposeServerResponse(Enum):
    RUN_CUSTOM_PYTHON_SCRIPT = "CUSTOM_SCRIPT"
    SAVE_VN_DATA = "SAVE"
    GET_VN_DATA = "GET"
    REGULAR_LICENSE_LOOKUP = "VERIFY"
    
    def __str__(self):
        """
        Return the lowercase value of the enum.
        """
        return self.value.lower()


class PostgreSQLRequestHandler:
    """
    Deal with requests by the client that has a license key.

    Any license-key-only requests such as: get a variable's value, etc.
    """
    
    db_info = None

    def __init__(self):
        pass

    def _get_json_data_from_request(self) -> Dict:

        # If the request came from ReplyPost, any JSON data will
        # be in request.files (request.files["json"])

        # If the request came from ReplyReader, any JSON data will
        # be in request.form (request.form.get("ItemName"))

        json_data = None

        # Look for the JWT in request.files in case the request came
        # from ReplyPost.
        if "json" in self.request.files:

            json_data = self.request.files["json"].read().decode()

            if json_data:
                # Convert to a dictionary
                json_data = json.loads(json_data)

        if not json_data:
            # Maybe the license key was sent to us from ReplyWriter

            json_data = self.request.form

            if json_data:
                # Convert to a dictionary
                json_data = json_data.to_dict(flat=True)
            else:
                # There was no readable data. json_data will be an
                # ImmutableMultiDict with no values.

                # But here we're going to just set it to be a simple None
                json_data = None

        return json_data

    def db_redeem_or_update_license_key(self, data: Dict):
        """
        Generate a new license key based on a payment transaction ID
        or update a payment row to reflect an existing license key key_id.
        """

        db_handler = SQLConnectionManager(PostgreSQLRequestHandler.db_info)
        
        transaction_id = data.get("transaction_id")
        vn_name = data.get("vn_name")
        
        # There may or may not be an existing license key here.
        license_key = data.get("license_key")

        # We need to make sure the given license key is valid
        # for the given visual novel.

        parameters = {"arg_transaction_id": transaction_id,
                      "arg_vn_name": vn_name,
                      "arg_license_key": license_key}

        # Send the request to PostgreSQL
        result: QueryResultStatus
        value: QueryData
        result, value = db_handler.run_query(
            "SELECT license.redeem_or_update_license_key(%(arg_transaction_id)s, %(arg_vn_name)s, %(arg_license_key)s) AS v_result;",
            parameters)

        if result == QueryResultStatus.FAILED:

            reply_with_code = "error-unknown"
            return reply_with_code

        elif result == QueryResultStatus.SUCCESS:
            # The query connection was successful, but was the query
            # itself able to get anything useful from the database?

            query_result: str = value.get_result()

            return query_result

    def run_custom_python_script(self, query_result: Dict, vn_data: Dict,
                                 vn_name: str, license_key: str) -> str:
        """
        Run a custom Python script and return what the custom script
        provides.

        This function is run after db_verify_license() has successfully
        verified the license. We use this to run a custom Python script.
        """

        """
        Attempt to remove these two keys because the user-defined
        Python script doesn't need them.
        vn_name is already being passed to the Python script,
        we don't need to send it twice.
        """
        # If the keys are not found, no exception will occur.
        query_result.pop("success", None)
        query_result.pop("vn_name", None)

        # Send what was returned by PostgreSQL to a custom
        # Python script for further processing.
        custom_lvnauth_script = run_vn_script(
            vn_name=vn_name,
            license_key=license_key,
            client_data=vn_data,
            database_data=query_result,
        )

        # Did we get a custom LVNAuth script from the user-defined
        # Python script?
        if not custom_lvnauth_script:
            # No custom script was received. Send the ok-script-
            # header to the client, without a script.
            return "ok-script-"
        
        # custom_vn.py not found?
        elif custom_lvnauth_script == "error-custom_script_file_not_found":
            return "error-custom_script_file_not_found"
        
        elif custom_lvnauth_script == "error-script":
            # There was an error in the custom Python script.
            # Let the client know.
            return "error-script"
        else:
            # Yes, send a custom LVNAuth script to the client.
            return f"ok-script-{custom_lvnauth_script}"

    def db_verify_license(self,
                          data: Dict,
                          purpose: PurposeServerResponse) -> str:
        """
        Check if the given web key (license key) is valid
        for the given visual novel. After the license is successfully
        verified to be valid, potentially perform additional actions in
        the database since we're already there; depending on the value of
        the purpose variable.

        Arguments:

        - data: a dictionary that contains the license key and visual
        novel name. That way, PostgreSQL can check to make sure the license
        key is for the given visual novel and whether it's an active license.

        - purpose: we use this to determine what additional action to perform
        in the database after a successful license verification.

        The possible values include:

        REGULAR_LICENSE_LOOKUP
        -----------
        This is the most simple purpose. It checks whether the given
        license key is valid (not expired, not owing, associated with the
        given visual novel name). A response is sent back to the client,
        letting the client know whether the license key is valid or not.

        All the other purpose enums will do the same above check (license
        verification), as well was one additional action, such as:

        RUN_CUSTOM_PYTHON_SCRIPT
        -----------
        What it does:
        The plpgsql procedure: custom_script.remote_request() will run
        automatically. That plpgsql procedure is used for generating a custom
        web script on the PostgreSQL-side. What it returns will be sent to
        a Python script, which can optionally be further edited by the visual
        novel author. A custom LVNAuth script will be returned to the client.

        SAVE_VN_DATA
        -----------
        Save one or more key/value pairs to the database.
        A simple response will be returned to the client, letting the
        client know that the save was successful.

        GET_VN_DATA
        -----------
        Get one value for a given key from the database.
        The value will be sent to the client so it can be used in
        the visual novel.
        """

        # The license key we need to check. We check in PostgreSQL.
        license_key = data.get("LicenseKey")

        # The name of the visual novel we need to check the license
        # key against. This is to ensure the license key is part of a package
        # that is associated with the given visual novel, and some other
        # visual novel that's not associated with the given license key.
        vn_name = data.get("VisualNovelName")

        # These two will be available if the verify_license() method (this
        # method) is being called to request a remote LVNAuth script.
        # These will get passed to the custom script in PostgreSQL and then
        # eventually to a user-defined Python script.
        episode = data.get("Episode")
        purpose = data.get("Purpose")
        vn_data = data.get("VisualNovelData")
        
        # Get the string representation of the purpose for PostgreSQL.
        purpose_for_db = str(purpose)

        # This data will be sent to PostgreSQL so the visual novel author
        # can add their own logic to a custom defined plpgsql function.
        # After PostgreSQL, this data will be sent to a user-defined
        # Python script for additional optional processing.
        vn_data = {
            "VisualNovelData": vn_data,
            "Purpose": purpose_for_db,
            "Episode": episode,
        }

        # Convert the vn_data dictionary to JSON, because PostgreSQL won't
        # accept a Python dict, just JSON in this base.
        vn_data_for_db = json.dumps(vn_data)

        db_handler = SQLConnectionManager(PostgreSQLRequestHandler.db_info)

        # We need to make sure the given license key is valid
        # for the given visual novel.

        # Should PostgreSQL run a custom plpgsql script to generate a LVNAuth script?
        run_remote_request = purpose == PurposeServerResponse.RUN_CUSTOM_PYTHON_SCRIPT
        save_data_request = purpose == PurposeServerResponse.SAVE_VN_DATA
        get_data_request = purpose == PurposeServerResponse.GET_VN_DATA

        v_result = None
        parameters = {
            "arg_license_key": license_key,
            "arg_vn_name": vn_name,
            "arg_run_remote_request": run_remote_request,
            "arg_vn_data": vn_data_for_db,
            "arg_save_data_request": save_data_request,
            "arg_get_data_request": get_data_request,
            "v_result": v_result,
        }

        # Send the request to PostgreSQL
        result: QueryResultStatus
        value: QueryData
        result, value = db_handler.run_query(
            "CALL license.lookup_license_details(%(arg_license_key)s, %(v_result)s, %(arg_vn_name)s, %(arg_run_remote_request)s, %(arg_vn_data)s, %(arg_save_data_request)s, %(arg_get_data_request)s);",
            parameters,
        )

        if result == QueryResultStatus.FAILED:

            reply_with_code = "error-unknown"
            return reply_with_code

        elif result == QueryResultStatus.SUCCESS:
            # The query connection was successful, but was the query
            # itself able to get anything useful from the database?

            query_result: Dict = value.get_result()

            # If the query ran but did not yield the data the client
            # was requesting, there will be a reason.
            success = query_result.get("success")
            msg = query_result.get("reason")
            if not msg:
                msg = ""

            # Examples of messages from PostgreSQL:
            # error-license_key_not_found
            # error-license_key_not_associated_with_provided_vn
            # ok
            # etc..
            if not success:
                return msg

            else:

                # Run a custom Python script after the license verification?
                if purpose in (PurposeServerResponse.RUN_CUSTOM_PYTHON_SCRIPT, 
                PurposeServerResponse.GET_VN_DATA):

                    # Return the results of the custom Python script to the client.
                    return self.run_custom_python_script(
                        query_result=query_result,
                        vn_data=vn_data,
                        vn_name=vn_name,
                        license_key=license_key,
                    )

                elif purpose == PurposeServerResponse.SAVE_VN_DATA:

                    # Data was saved to PostgreSQL. Let the client know
                    # the save was successful.
                    return "ok-save"

                elif purpose == PurposeServerResponse.REGULAR_LICENSE_LOOKUP:

                    # A license lookup was successful.
                    # Let the client know.
                    return "ok"

    def db_on_kofi_payment_received(self, data: Dict) -> str:
        """
        Parse the payment notification from kofi and add the transaction ID
        to the payment table, which will end up waiting for the user to
        redeem the payment row.
        """
        
        token = data.get("verification_token")
        amount = data.get("amount")
        currency = data.get("currency")
        tier_name = data.get("tier_name")
        transaction_id = data.get("kofi_transaction_id")
        is_first_subscription_payment = data.get("is_first_subscription_payment")        

        parameters = {
            "arg_amount_paid": amount,
            "arg_currency": currency,
            "arg_tier_name": tier_name,
            "arg_transaction_id": transaction_id,
            "arg_token": token, 
            "arg_is_first_subscription": is_first_subscription_payment,
        }
        
        db_handler = SQLConnectionManager(PostgreSQLRequestHandler.db_info)

        # Send the request to PostgreSQL
        result: QueryResultStatus
        value: QueryData
        result, value = db_handler.run_query(
            "SELECT license.on_payment_received(%(arg_amount_paid)s, %(arg_currency)s, %(arg_tier_name)s, %(arg_transaction_id)s, %(arg_token)s, %(arg_is_first_subscription)s) AS v_result;",
            parameters,
        )
        

        if result == QueryResultStatus.FAILED:

            reply_with_code = "error-unknown"
            return reply_with_code

        elif result == QueryResultStatus.SUCCESS:
            # The query connection was successful, but was the query
            # itself able to get anything useful from the database?

            query_result: Dict = value.get_result()

            if query_result == "error-token_not_found":
                print("The token that was sent from the website was not found in the database.\nTo add a trusted token, use the command: webhooktokenadd")
            
            elif query_result == "error-tier_name_not_provided":
                print("A tier name was not provided by Kofi. Only subscriptions with Tier names are supported in LVNAuthWeb.")

            elif query_result == "error-transaction_id_already_exists":
                print("The provided Transaction ID already exists.")
            
            elif query_result == "ok":
                print("A payment notification was successfully received.")

            else:
                print("An unknown error occurred when attempting to read a payment notification.")

            return query_result
        