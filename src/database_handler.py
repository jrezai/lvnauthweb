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

import psycopg as pg
from psycopg_pool import ConnectionPool
from config_handler import ConfigHandler
from enum import Enum, auto
from typing import List



class QueryResultStatus(Enum):
    SUCCESS = auto()
    FAILED = auto()


class QueryData:
    """
    This class expects a regular database tuple to be given to it,
    along with the column names that were returned from PostgreSQL.
    
    Once it has that, it will zip the column names with the rows
    so that we can access the columns using the column names, like a 
    regular Python dictionary.
    """

    def __init__(self, column_names, tuple_rows):
        """
        Take the column names and rows as a tuple and zip them
        so that we can access the columns of the rows using a Key/Value pair
        with a regular Python dictionary.
        
        Arguments:
        
        - column_names: a list of column names in the database results.
        
        - tuple_rows: the tuple rows that were returned by PostgreSQL.
        
        """

        self.column_names = column_names
        self.tuple_rows = tuple_rows
        self.json_ready_rows = list(tuple_rows).copy()

        new_list = []
        for row in self.tuple_rows:
            new_list.append(dict(zip(column_names, row)))

        self.dict_rows = new_list

        # print(f"Column names are: {column_names}, rows are: {row}")
        # print("We totally have", self.dict_rows)

    def get_count(self):
        """
        Get the total number of rows.
        """

        return len(self.dict_rows)

    def get_all_data(self) -> List:
        # Return a list of dictionaries that has all the rows and columns.

        return self.dict_rows

    def get_value(self, row_index, column_name):
        """
        Get a value of a column using the row index and the column's name.
        
        Arguments:
        
        - row_index: the zero-based index of the row to get the data for.
        
        - column_name: the name of the column to get the data for.
        
        Return: str or bool (if the column returns a bool value from
        PostgreSQL, it'll be bool here too)
        """

        value = None

        try:

            value = self.dict_rows[row_index][column_name]

        except TypeError:
            print("Error: Could not read data from QueryData")

        finally:
            return value

    def get_result(self) -> str | None:
        """
        Attempt to get the result of the column 'v_result', which
        is used by procedures and functions to tell the caller the result
        of the database call.

        return: a string with a value, such as 'ok' or an error,
        such as 'error-item_already_exists', or None if the v_result
        column is not found.
        """
        return self.get_value(0, "v_result")

    def get_variable_value(self, variable_name: str):
        """
        Attempt to get the result of a column that matches the given
        variable name. For example 'v_result' is a variable name
        and also gets returned as a column name in the database procedure
        results.

        We can use this method or also .get_result() for a 'v_result'
        variable, but for other variables such as 'v_item_details', this
        method should be used.

        Arguments:
            - variable_name: the variable/column name to get the results for.
        """
        return self.get_value(0, variable_name)


class SQLConnectionManager:
    """
    Handles the connection to PostgreSQL.
    
    Usage: SQLConnectionManager.run_query(...)
    
    This class is thread-safe because the connection to the database
    is thread-safe.
    
    The special point about this class is that you can use it like this:
      result = SQLConnectionManager.run_query("SELECT registration.is_new_captcha_allowed(%s)", (client_ip,))
    """
    
    db_info = None

    def __init__(self, db_info: str | None = None):
        
        """
        Arguments:
        
        - db_info: the database credentials may be passed in from the caller
        if the caller already has it. Check if we already have the credentials
        and if not, record them. If this class already has the credentials,
        just ignore the db_info that's being passed here as it will be the same
        as what we already have.
        """
        
        # Record the database credentials if it's not already recorded.
        if db_info:
            if not SQLConnectionManager.db_info:
                SQLConnectionManager.db_info = db_info
        
        #self.pool = ConnectionPool(conninfo=db_info,
                                   #min_size=2, max_size=3,
                                   #open=True,
                                   #check=ConnectionPool.check_connection)
    
        #print("Pool ready")
        
    #def _get_connection_manager(self) -> SQLConnectionManager | None:
        #"""
        #Return a connection manager, which is used for communicating with
        #PostgreSQL.
        #"""
        #credentials = self._get_connection_credentials()
        #if not credentials:
            #return
        
        #return SQLConnectionManager(*credentials)
        
    def reconnect_failed(self) -> str:
        # Attempting to reconnect to PostgreSQL has failed (reconnect_timeout)
        # has been reached, so now this method has run.
        
        return (QueryResultStatus.FAILED, 'error-reconnect_failed')

    def run_query(self, query_text: str, *args, **kwargs) -> tuple:

        try:

            with ConnectionPool(self.db_info,
                                open=True,
                                min_size=2, max_size=3,
                                reconnect_failed=self.reconnect_failed) as pool:
                
                
                # Wait until min_size connections are available.
                # pool.wait()
                
                with pool.connection() as conn:
    
                    # Prepare to run a query.
                    cur: pg.Cursor
                    with conn.cursor() as cur:
    
                        # Send query
                        cur.execute(query_text, *args)
    
                        # Initialize (we may not get any data back from postgres, 
                        # so we set it to None in case we need to reference it)
                        query_data = None
    
                        # print("The total row count returned is:", curs.rowcount)
    
                        # If we have data returned, both curs.rowcount and 
                        # curs.description will have a value.
    
                        # If we don't have a value returned, such as in the case 
                        # of a simple INSERT statement,
                        # then curs.rowcount will be the number of rows affected, 
                        # and curs.description is None
    
                        # So make sure we have a value in both before trying to 
                        # read anything from the results.
                        # We do this check here because we may not have 
                        # anything to read.
                        if cur.rowcount and cur.description:
                            # Get the column names that were returned.
                            column_names = [desc[0] for desc in cur.description]
    
                            # print("The column names are:", column_names)
    
                            # Get all the rows
                            rows = cur.fetchall()
    
                            query_data = QueryData(column_names, rows)
    
                            # print(f"--The value is {query_data.get_all_data()}")
                            # print(f"---value is {query_data}")
                            # print("The type is:", type(rows[0]))
                            # print("The value is", rows[0]["insert_date"])
                            
                        


        except (Exception, pg.Error) as e:
            print("Error connecting or getting results from PostgreSQL:", e,
                  "in query,", query_text)

            result = QueryResultStatus.FAILED
            return (result, None)

        else:

            result = QueryResultStatus.SUCCESS

            return (result, query_data)
