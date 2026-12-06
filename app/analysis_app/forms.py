from django import forms


class CompanyForm(forms.Form):
    company = forms.CharField(label='회사명', max_length=100, strip=True, widget=forms.TextInput(attrs={'placeholder': '회사명을 입력하세요. 예: 삼성', 'autocomplete': 'off'}))
    summarize = forms.BooleanField(label='전체 댓글 요약도 생성', required=False, initial=True)
