export interface ScenarioDelivered {
  selling_price: number;
  gst_liability: number;
  net_revenue: number;
  product_cost: number;
  packaging_cost: number;
  net_logistics_cost: number;
  ad_spend: number;
  net_profit: number;
  profit_margin_pct: number;
  meesho_cash_settlement: number;
  meesho_bank_payout?: number;
  reconciled_net_cash?: number;
  net_gst_remittance?: number;
  gst_tcs_recoverable: number;
  it_tds_recoverable: number;
  cash_reconciliation?: Record<string, any>;
}

export interface ScenarioRto {
  net_profit: number;
  damage_loss: number;
  net_shipping_lost: number;
  packaging_degradation: number;
  ad_spend_lost: number;
}

export interface ScenarioCustomerReturn {
  net_profit: number;
  damage_loss: number;
  two_way_shipping_lost: number;
  packaging_lost: number;
  ad_spend_lost: number;
}

export interface ScenarioBlendedExpected {
  expected_realized_revenue: number;
  expected_garment_cost: number;
  expected_packaging_cost: number;
  expected_logistics_cost: number;
  expected_gst_payable: number;
  expected_ad_spend: number;
  total_expected_costs: number;
  expected_profit: number;
  expected_margin_pct: number;
  nominal_margin_pct?: number;
  delivery_probability: number;
  rto_probability: number;
  return_probability: number;
}

export interface PricingCalculationRequest {
  product_id?: string;
  purchase_cost_per_piece: number;
  pack_quantity: number;
  packaging_cost: number;
  forward_shipping: number;
  customer_return_shipping: number;
  rto_shipping_fee: number;
  commission_rate: number;
  ad_spend_per_order: number;
  gst_rate_apparel: number;
  gst_rate_logistics: number;
  gst_tcs_rate: number;
  it_tds_rate: number;
  is_itc_eligible: boolean;
  target_selling_price: number;
  target_mrp?: number;
  transaction_date?: string;
  target_margin_pct: number;
  rto_probability: number;
  customer_return_probability: number;
  damage_on_return_probability: number;
  save_to_history?: boolean;
}

export interface PricingCalculationResponse {
  inputs: Record<string, any>;
  pricing: {
    active_selling_price: number;
    breakeven_price: number;
    recommended_price: number;
    status_indicator: string;
    price_per_piece: number;
    mrp_validation?: {
      declared_mrp?: number;
      selling_price: number;
      is_valid: boolean;
      selling_price_within_mrp: boolean;
      selling_price_equals_mrp: boolean;
      selling_price_below_mrp: boolean;
      selling_price_above_mrp: boolean;
      mrp_inclusive_of_taxes: boolean;
      requires_seller_confirmation: boolean;
      status: string;
      message: string;
    };
  };
  scenarios: {
    delivered: ScenarioDelivered;
    rto: ScenarioRto;
    customer_return: ScenarioCustomerReturn;
    blended_expected: ScenarioBlendedExpected;
  };
  competitor_comparison?: {
    available?: boolean;
    count?: number;
    avg_price?: number;
    min_price?: number;
    max_price?: number;
  };
}

export interface TaxRule {
  id: string;
  tax_code: string;
  tax_name: string;
  rate: number;
  effective_date: string;
  official_source: string;
  is_recoverable_credit: boolean;
  last_verified_date: string;
}
