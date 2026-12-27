import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Zippto Night Owl | Executive BI", page_icon="🦉", layout="wide")

# Custom Modern CSS
st.markdown("""
<style>
    .main {background-color: #0e1117;}
    div[data-testid="stMetric"] {
        background-color: #161b22;
        border: 1px solid #30363d;
        padding: 16px;
        border-radius: 12px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3);
    }
    .insight-box {
        background: linear-gradient(135deg, #1f2937 0%, #111827 100%);
        border-left: 5px solid #f59e0b;
        padding: 18px;
        border-radius: 10px;
        margin-bottom: 20px;
        color: #f3f4f6;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    df = pd.read_csv("zippto_clean_arranged_table.csv")
    df['Experiment_Group'] = df['Experiment_Group'].fillna('unassigned')
    return df

df = load_data()

# Sidebar Filters
st.sidebar.header("🎛️ Interactive Filters")
cities = st.sidebar.multiselect("Select City", options=sorted(df['City'].unique()), default=sorted(df['City'].unique()))
time_bands = st.sidebar.multiselect("Select Time Band", options=sorted(df['Time_Band'].unique()), default=sorted(df['Time_Band'].unique()))
weeks = st.sidebar.slider("Select Week Range (Post-Launch)", int(df['Week'].min()), int(df['Week'].max()), (int(df['Week'].min()), int(df['Week'].max())))
exp_groups = st.sidebar.multiselect("Experiment Group", options=sorted(df['Experiment_Group'].unique()), default=sorted(df['Experiment_Group'].unique()))

filtered = df[
    (df['City'].isin(cities)) &
    (df['Time_Band'].isin(time_bands)) &
    (df['Week'].between(weeks[0], weeks[1])) &
    (df['Experiment_Group'].isin(exp_groups))
]

# Header
st.title("🦉 Zippto Night Owl — Unit Economics & Experiment Intelligence")
st.caption("Post-Launch Performance (Weeks 9–16 | 28 Sep – 22 Nov 2026) • Cleaned & Verified Dataset")

# AI Decision Banner
st.markdown("""
<div class="insight-box">
    <b>🤖 AI Executive Recommendation (CFO Decision Brief):</b><br>
    • <b>Verdict:</b> Do <b>NOT</b> shut down Night Owl; pivot to <b>Prune & Reprice</b>.<br>
    • <b>Keep Bengaluru (₹-4.69/order) & Mumbai (₹-12.34/order)</b> active (variable-margin positive at +₹45.87/order; near break-even).<br>
    • <b>Pause/Consolidate Hyderabad (₹-54.67) & Gurugram (₹-53.49)</b> where low volume cannot absorb ₹2,300/store/night fixed overhead.<br>
    • <b>End Blanket Free Delivery:</b> Novelty lift decayed from <b>+37.85% (Wk 9) to +0.91% (Wk 16)</b> while cutting margin by ₹24.70/order. Replace with a <b>₹499 MOV</b> threshold.
</div>
""", unsafe_allow_html=True)

# Top KPI Cards
tot_orders = filtered['Total_Orders'].sum()
net_gmv = filtered['Net_GMV'].sum()
net_cm = filtered['Net_Contribution_Margin'].sum()
cm_per_order = net_cm / tot_orders if tot_orders > 0 else 0
ontime_pct = (filtered['OnTime_Orders'].sum() / tot_orders * 100) if tot_orders > 0 else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Total Delivered Orders", f"{tot_orders:,}", "Post-Launch Cleaned")
c2.metric("Net GMV (After Refunds)", f"₹{net_gmv/1e7:.2f} Cr", f"₹{net_gmv:,.0f}")
c3.metric("Contribution Margin / Order", f"₹{cm_per_order:.2f}", f"Total: ₹{net_cm:,.0f}", delta_color="normal" if cm_per_order >= 0 else "inverse")
c4.metric("On-Time Delivery %", f"{ontime_pct:.2f}%", "Night: 80.31% vs Day: 66.58%")

st.divider()

# Row 2: Side-by-Side Interactive Charts
col1, col2 = st.columns(2)

with col1:
    st.subheader("📊 Contribution Margin / Order by City & Time Band")
    city_band = filtered.groupby(['City', 'Time_Band'], as_index=False).agg({'Net_Contribution_Margin': 'sum', 'Total_Orders': 'sum'})
    city_band['Margin_Per_Order'] = (city_band['Net_Contribution_Margin'] / city_band['Total_Orders']).round(2)
    fig1 = px.bar(
        city_band, x='City', y='Margin_Per_Order', color='Time_Band', barmode='group',
        text='Margin_Per_Order', color_discrete_sequence=['#3b82f6', '#f97316'],
        labels={'Margin_Per_Order': 'Margin / Order (₹)'}
    )
    fig1.update_traces(texttemplate='₹%{text}', textposition='outside')
    fig1.update_layout(template="plotly_dark", height=400)
    st.plotly_chart(fig1, use_container_width=True)

with col2:
    st.subheader("📈 Weekly Order Trend: Free Delivery vs Control (Novelty Decay)")
    wk_df = filtered[filtered['Experiment_Group'].isin(['free_delivery', 'control'])].groupby(['Week', 'Experiment_Group'], as_index=False)['Total_Orders'].sum()
    fig2 = px.line(
        wk_df, x='Week', y='Total_Orders', color='Experiment_Group', markers=True,
        color_discrete_map={'free_delivery': '#10b981', 'control': '#6366f1'},
        labels={'Total_Orders': 'Delivered Orders'}
    )
    fig2.update_layout(template="plotly_dark", height=400)
    st.plotly_chart(fig2, use_container_width=True)

# Row 3: City -> Store Drill-down Table
st.subheader("🏬 City & Dark-Store Performance Drill-Down")
selected_city_drill = st.selectbox("Filter Store Table by City:", ["All Cities"] + sorted(filtered['City'].unique()))
drill_df = filtered if selected_city_drill == "All Cities" else filtered[filtered['City'] == selected_city_drill]

store_summary = drill_df.groupby(['City', 'Store_ID', 'Time_Band'], as_index=False).agg(
    Orders=('Total_Orders', 'sum'),
    Net_GMV=('Net_GMV', 'sum'),
    Night_Store_Cost=('Night_Store_Cost', 'sum'),
    Net_Margin=('Net_Contribution_Margin', 'sum'),
    OnTime_Orders=('OnTime_Orders', 'sum')
)
store_summary['Margin_Per_Order (₹)'] = (store_summary['Net_Margin'] / store_summary['Orders']).round(2)
store_summary['OnTime (%)'] = ((store_summary['OnTime_Orders'] / store_summary['Orders']) * 100).round(2)
store_summary = store_summary.drop(columns=['OnTime_Orders']).sort_values(by=['City', 'Time_Band', 'Margin_Per_Order (₹)'], ascending=[True, True, False])

st.dataframe(store_summary, use_container_width=True, hide_index=True)
