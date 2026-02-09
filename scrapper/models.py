from django.db import models

from django.contrib.auth import get_user_model

User = get_user_model()



class State(models.Model):
    code = models.CharField(max_length=2, unique=True)
    name = models.CharField(max_length=50)

    def __str__(self):
        return f"{self.name} ({self.code})"
    

class County(models.Model):
    state = models.ForeignKey(State, on_delete=models.CASCADE, related_name='counties')
    name = models.CharField(max_length=100)
    base_url = models.URLField()
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ('state', 'name')

    def __str__(self):
        return f"{self.state.code} - {self.name}"
    

class MiamiAuction(models.Model):
    auction_id = models.CharField(max_length=50, unique=True)

    auction_date = models.DateField()
    start_time = models.CharField(max_length=50)

    auction_type = models.CharField(max_length=50, blank=True)
    case_number = models.CharField(max_length=100, blank=True)

    final_judgment_amount = models.CharField(max_length=50, blank=True)
    parcel_id = models.CharField(max_length=50, blank=True)

    property_address = models.CharField(max_length=255, blank=True)
    city_state_zip = models.CharField(max_length=255, blank=True)

    assessed_value = models.CharField(max_length=50, blank=True)
    plaintiff_max_bid = models.CharField(max_length=50, blank=True)
    
    county = models.CharField(max_length=50, blank=True)
    state = models.CharField(max_length=50, blank=True)
    auction_status = models.CharField(max_length=50, blank=True)
    
    updated_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    auction_url = models.URLField(blank=True)
    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="miami_auctions"
    )

    class Meta:
        db_table = "miami_auction"
        indexes = [
            models.Index(fields=["auction_id"]),
            models.Index(fields=["auction_date"]),
        ]

    def __str__(self):
        return f"Auction {self.auction_id}"




# class County(models.Model):
#     state = models.ForeignKey(State, on_delete=models.CASCADE, related_name='states')  # e.g. FL
#     county = models.ForeignKey(State, on_delete=models.CASCADE, related_name='counties')
#     base_url = models.URLField()

#     is_active = models.BooleanField(default=True)

#     class Meta:
#         unique_together = ("state", "name")
#         ordering = ["state", "name"]

#     def __str__(self):
#         return f"{self.name}, {self.state}"
