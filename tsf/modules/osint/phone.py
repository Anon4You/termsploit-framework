import sys

from ...module import Opt, module


@module(
    path="auxiliary/osint/phone",
    name="Phone Number Lookup",
    description="Validate a phone number and resolve carrier, region and line type.",
    options=[
        Opt("PHONE", "Phone number to inspect", required=True),
        Opt("REGION", "Default region code (ISO 3166-1 alpha-2)", default="US"),
    ],
)
def run(opts):
    number = opts["PHONE"]
    region = (opts.get("REGION") or "US").upper()

    try:
        import phonenumbers
        from phonenumbers import carrier, geocoder, timezone
    except ImportError:
        sys.stderr.write("[-] install the phonenumbers package: pip install phonenumbers\n")
        return 2

    try:
        parsed = phonenumbers.parse(number, region)
    except phonenumbers.NumberParseException as exc:
        sys.stderr.write(f"[-] cannot parse number: {exc}\n")
        return 2

    valid = phonenumbers.is_valid_number(parsed)
    kind = phonenumbers.number_type(parsed)
    type_names = {
        phonenumbers.PhoneNumberType.MOBILE: "mobile",
        phonenumbers.PhoneNumberType.FIXED_LINE: "fixed line",
        phonenumbers.PhoneNumberType.FIXED_LINE_OR_MOBILE: "fixed line or mobile",
        phonenumbers.PhoneNumberType.TOLL_FREE: "toll free",
        phonenumbers.PhoneNumberType.PREMIUM_RATE: "premium rate",
        phonenumbers.PhoneNumberType.VOIP: "voip",
        phonenumbers.PhoneNumberType.PERSONAL_NUMBER: "personal",
        phonenumbers.PhoneNumberType.PAGER: "pager",
        phonenumbers.PhoneNumberType.UAN: "uan",
        phonenumbers.PhoneNumberType.VOICEMAIL: "voicemail",
        phonenumbers.PhoneNumberType.UNKNOWN: "unknown",
    }

    rows = [
        ["Number", phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)],
        ["National", phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.NATIONAL)],
        ["Valid", "yes" if valid else "no"],
        ["Type", type_names.get(kind, "unknown")],
        ["Region", geocoder.description_for_number(parsed, "en") or "-"],
        ["Carrier", carrier.name_for_number(parsed, "en") or "-"],
        ["Timezone", ", ".join(timezone.time_zones_for_number(parsed)) or "-"],
    ]
    for key, value in rows:
        print(f"  {key:<10} {value}")
    return 0 if valid else 1
