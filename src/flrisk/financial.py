def insured_payout(gross, deductible, limit):
    return (gross - deductible).clip(lower=0).clip(upper=limit)


def apply_policy_terms(df):
    df = df.copy()
    df["gross_damage"] = df["replacement_value"] * df["damage_fraction"]
    df["insured_payout"] = insured_payout(
        df["gross_damage"], df["deductible"], df["coverage_limit"]
    )
    return df
