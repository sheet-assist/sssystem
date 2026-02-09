from django import forms
from .models import MiamiAuction

class MiamiAuctionForm(forms.ModelForm):
    class Meta:
        model = MiamiAuction
        fields = [
            "auction_id",
            "auction_date",
            "start_time",
            "auction_type",
            "case_number",
            "final_judgment_amount",
            "parcel_id",
            "property_address",
            "city_state_zip",
            "assessed_value",
            "plaintiff_max_bid",
            "county",
            "state",
            "auction_status",
        ]

        widgets = {
            "auction_date": forms.DateInput(attrs={"type": "date"}),
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
