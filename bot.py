import json

import os

import sys

import time

import urllib.error

import urllib.parse

import urllib.request

# BIKELIFE community settings

GROUP_ID = "791746392"

ROLE_ID = "928180223"

API_KEY = os.environ.get("ROBLOX_API_KEY")

BASE_URL = (

    f"https://apis.roblox.com/cloud/v2/groups/{GROUP_ID}"

)

ROLE_PATH = f"groups/{GROUP_ID}/roles/{ROLE_ID}"

def api_request(path, method="GET", payload=None):

    url = BASE_URL + path

    headers = {

        "x-api-key": API_KEY,

        "Content-Type": "application/json"

    }

    data = None

    if payload is not None:

        data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(

        url,

        data=data,

        headers=headers,

        method=method

    )

    for attempt in range(5):

        try:

            with urllib.request.urlopen(

                request, timeout=30

            ) as response:

                result = response.read().decode("utf-8")

                return json.loads(result) if result else {}

        except urllib.error.HTTPError as error:

            details = error.read().decode("utf-8", errors="replace")

            if error.code == 429 or error.code >= 500:

                if attempt < 4:

                    time.sleep(2 ** attempt)

                    continue

            raise RuntimeError(

                f"Roblox API error {error.code}: {details}"

            )

        except urllib.error.URLError as error:

            if attempt < 4:

                time.sleep(2 ** attempt)

                continue

            raise RuntimeError(f"Connection error: {error}")

    raise RuntimeError("API request failed after retries.")

def get_all_members():

    members = []

    page_token = None

    while True:

        query = {"maxPageSize": 100}

        if page_token:

            query["pageToken"] = page_token

        path = "/memberships?" + urllib.parse.urlencode(query)

        result = api_request(path)

        members.extend(result.get("groupMemberships", []))

        page_token = result.get("nextPageToken")

        if not page_token:

            break

    return members

def assign_role(membership):

    membership_path = membership.get("path", "")

    if not membership_path.startswith(

        f"groups/{GROUP_ID}/memberships/"

    ):

        print("Skipping invalid membership path.")

        return False

    membership_id = membership_path.rsplit("/", 1)[-1]

    if not membership_id:

        return False

    existing_roles = membership.get("roles", [])

    if ROLE_PATH in existing_roles:

        return False

    endpoint = (

        f"/memberships/{urllib.parse.quote(membership_id, safe='')}"

        ":assignRole"

    )

    api_request(

        endpoint,

        method="POST",

        payload={"role": ROLE_PATH}

    )

    print(f"Assigned Community Tag to {membership_id}")

    time.sleep(0.25)

    return True

def main():

    if not API_KEY:

        print("ERROR: ROBLOX_API_KEY secret is missing.")

        return 1

    print("BIKELIFE Community Auto Role Bot")

    print("Finding existing community members...")

    try:

        members = get_all_members()

        print(f"Found {len(members)} members.")

        assigned = 0

        already_assigned = 0

        for member in members:

            if assign_role(member):

                assigned += 1

            else:

                already_assigned += 1

        print("--------------------------------")

        print("BOT FINISHED")

        print(f"New roles assigned: {assigned}")

        print(f"Already had role / skipped: {already_assigned}")

        print("--------------------------------")

        return 0

    except Exception as error:

        print(f"BOT FAILED: {error}")

        return 1

if __name__ == "__main__":

    sys.exit(main())
