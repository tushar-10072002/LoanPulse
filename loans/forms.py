from django import forms

from .models import LoanApplication


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = LoanApplication
        fields = ["product", "amount", "tenure", "monthly_income", "existing_emi",
                  "collateral_value", "document"]

    def clean(self):
        data = super().clean()
        product, amount, tenure = data.get("product"), data.get("amount"), data.get("tenure")
        if product and amount and not product.min_amount <= amount <= product.max_amount:
            self.add_error("amount", f"Allowed range: {product.min_amount} to {product.max_amount}.")
        if product and tenure and tenure > product.max_tenure:
            self.add_error("tenure", f"Maximum tenure is {product.max_tenure} months.")
        return data


class AssessForm(forms.Form):
    credit_score = forms.IntegerField(min_value=300, max_value=900, label="Credit score (simulated)")
    employment_years = forms.DecimalField(min_value=0, max_value=50, decimal_places=1)
    on_time_ratio = forms.DecimalField(min_value=0, max_value=1, decimal_places=2,
                                       label="Past on-time ratio (0 to 1)")


class DecisionForm(forms.Form):
    remarks = forms.CharField(max_length=250)


class PaymentForm(forms.Form):
    amount = forms.DecimalField(min_value=1, decimal_places=2, max_digits=12)
    reference_no = forms.CharField(max_length=40)
