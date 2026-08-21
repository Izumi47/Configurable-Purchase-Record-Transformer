OUTPUT_COLUMNS = 68


def _header(*fields: str) -> list[str]:
    """Build one fixed-width generic import header row."""
    if len(fields) > OUTPUT_COLUMNS:
        raise ValueError("Header definition exceeds the configured output width")
    return list(fields) + [""] * (OUTPUT_COLUMNS - len(fields))


TEMPLATE_HEADERS = [
    _header(
        "Requisition", "Record Identifier", "Requisition Title", "Submit For Approval?",
        "Need By Date", "Justification", "Department Name", "Buyer Note",
        "Requested By (Email)", "Requested By (Login)", "PCard Name", "Ship To Name",
        "Ship To Id", "Ship To Attention", "Ship To Street 1", "Ship To Street 2",
        "Ship To Street 3", "Ship To Street 4", "Ship To City", "Ship To State",
        "Ship To Postal Code", "Ship To Country/Region Code", "Ship To Country/Region Name",
        "Ship To Location Code", "Hide Price", "Legacy System PO Number", "Transition Flag",
        "Off Site Sales Address - Postal Codes", "User Company Codes",
        "Source System Name and Reference", "Requisition Total", "Calculated Tax Amount",
        "Strategic Sourcing Required", "Government Funded Contract?", "Comparative Sourcing",
        "Tax Message", "Ship To Address Company Code", "Budget Holder",
        "Used Supporting Application?",
    ),
    _header("Tag", "Object Number*", "Line Number", "Name*", "Description", "System Tag"),
    _header(
        "Requisition Line", "Record Identifier", "Line Number", "Catalogue Item Number",
        "Catalogue Item Name", "Non Catalogue Item Description", "Supplier Part Number",
        "Supplier Aux Part Number", "Quantity", "Price", "Need By Date",
        "Transmission Method Override", "Transmission Emails", "Supplier Name",
        "Supplier Number", "Supplier Site Code", "UOM Code", "Commodity Name",
        "Contract Name", "Currency Code", "Asset Tags", "Chart of Account Name",
        "Account Name", "Account Code", "Account Segment 1", "Account Segment 2",
        "Account Segment 3", "Account Segment 4", "Account Segment 5", "Account Segment 6",
        "Account Segment 7", "Account Segment 8", "Account Segment 9", "Account Segment 10",
        "Account Segment 11", "Account Segment 12", "Account Segment 13", "Account Segment 14",
        "Account Segment 15", "Account Segment 16", "Account Segment 17", "Account Segment 18",
        "Account Segment 19", "Account Segment 20", "Account Allocation Amount",
        "Account Allocation Percent", "Payment Term Code", "Shipping Term Code",
        "Budget Period Name", "Manufacturer Name", "Manufacturer Part Number",
        "Confirm By (In Hours)", "Order Confirmation Level", "Commodity Code",
        "Supplier Company Codes", "Vendor Category", "Reference ID 1", "Reference ID 2",
        "Reference ID 3", "Regional Tax", "Regional Tax Code", "Country/Region Key", "Linked?",
    ),
    _header(
        "Account Allocation", "Record Identifier", "Line Number", "Amount", "Percent",
        "Budget Period Name", "Account Name", "Account Code", "Account Segment 1",
        "Account Segment 2", "Account Segment 3", "Account Segment 4", "Account Segment 5",
        "Account Segment 6", "Account Segment 7", "Account Segment 8", "Account Segment 9",
        "Account Segment 10", "Account Segment 11", "Account Segment 12", "Account Segment 13",
        "Account Segment 14", "Account Segment 15", "Account Segment 16", "Account Segment 17",
        "Account Segment 18", "Account Segment 19", "Account Segment 20",
    ),
]
