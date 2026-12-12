
import json
import os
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

TARGET_ROLE = f"groups/{GROUP_ID}/roles/{ROLE_ID}"


def api_request(url, method="GET", data=None):
    headers = {
        "x-api-key": API_KEY,
        "Content-Type": "application/json",
    }

    body = None
    if data is not None:
        body = json.dumps(data).encode("utf-8")

    request = urllib.request.Request(
        url,
        headers=headers,
        data=body,
        method=method,
    )

    for attempt in range(5):
        try:
            with urllib.request.urlopen(
                request, timeout=30
            ) as response:
                result = response.read()
                return json.loads(result) if result else {}

        except urllib.error.HTTPError as error:
            details = error.read().decode("utf-8", errors="replace")

            if error.code == 429 or error.code >= 500:
                wait = int(error.headers.get("Retry-After", "5"))
                print(f"API error {error.code}. Retrying in {wait}s.")
                time.sleep(min(wait, 60))
                continue

            raise RuntimeError(
                f"Roblox API error {error.code}: {details}"
            )

        except urllib.error.URLError as error:
            if attempt == 4:
                raise RuntimeError(f"Network error: {error}")
            time.sleep(5)

    raise RuntimeError("API request failed after retries.")


def list_members():
    page_token = None
    seen_tokens = set()

    while True:
        params = {"maxPageSize": 100}

        if page_token:
            params["pageToken"] = page_token

        url = (
            BASE_URL
            + "/memberships?"
            + urllib.parse.urlencode(params)
        )

        result = api_request(url)

        for member in result.get("groupMemberships", []):
            yield member

        page_token = result.get("nextPageToken")

        if not page_token:
            break

        if page_token in seen_tokens:
            raise RuntimeError("Repeated pagination token.")

        seen_tokens.add(page_token)


def assign_role(member):
    membership_path = member.get("path", "")

    if not membership_path:
        print("Skipping membership without a resource path.")
        return False

    membership_id = membership_path.rsplit("/", 1)[-1]

    existing_roles = member.get("roles", [])

    if member.get("role"):
        existing_roles.append(member["role"])

    if TARGET_ROLE in existing_roles:
        return False

    url = (
        f"{BASE_URL}/memberships/"
        f"{membership_id}:assignRole"
    )

    api_request(
        url,
        method="POST",
        data={"role": TARGET_ROLE},
    )

    print(f"Assigned Community Tag to membership {membership_id}")
    return True


def main():
    if not API_KEY:
        raise RuntimeError("ROBLOX_API_KEY secret is missing.")

    print("Starting BIKELIFE Community Tag bot...")

    checked = 0
    assigned = 0

    for member in list_members():
        checked += 1

        if assign_role(member):
            assigned += 1

        time.sleep(0.15)

    print("Bot run completed.")
    print(f"Memberships checked: {checked}")
    print(f"Roles assigned: {assigned}")


if __name__ == "__main__":
    main()
