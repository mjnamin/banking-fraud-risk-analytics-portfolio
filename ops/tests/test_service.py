import os
from unittest.mock import patch

from ops.service import snowflake_connection


def test_snowflake_connection_uses_connector_key_file_password_parameter() -> None:
    variables = {
        "SNOWFLAKE_ACCOUNT": "account",
        "SNOWFLAKE_USER": "service_user",
        "SNOWFLAKE_ROLE": "service_role",
        "SNOWFLAKE_WAREHOUSE": "service_wh",
        "SNOWFLAKE_PRIVATE_KEY_PATH": "/run/secrets/key.p8",
        "SNOWFLAKE_PRIVATE_KEY_PASSPHRASE": "test-passphrase",
    }
    with (
        patch.dict(os.environ, variables),
        patch("snowflake.connector.connect") as connect,
    ):
        snowflake_connection()

    arguments = connect.call_args.kwargs
    assert arguments["private_key_file_pwd"] == "test-passphrase"
    assert "private_key_password" not in arguments
