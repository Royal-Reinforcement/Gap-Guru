import streamlit as st
import pandas as pd

APP_NAME = 'Gap Guru'

st.set_page_config(page_title=APP_NAME, page_icon='🧘🏻', layout='centered')

st.image(st.secrets['images']["rr_logo"], width=100)

st.title(APP_NAME)
st.info('Highlight the availability gaps within each Unit_Code calendar.')

file = st.file_uploader('Booking Summary Report | Booking Existing Between', type=['xlsx'])

if file:

    df                  = pd.read_excel(file)
    df                  = df[['Unit_Code','Booking_Number','First_Night','Last_Night']]
    df['First_Night']   = pd.to_datetime(df['First_Night'])
    df['Last_Night']    = pd.to_datetime(df['Last_Night'])
    df['Arrival']       = df['First_Night']
    df['Departure']     = df['Last_Night'] + pd.Timedelta(days=1)
    df                  = df[['Unit_Code','Booking_Number','Arrival','Departure']]

    st.divider()

    st.header('Settings')
    units = st.multiselect('Units to analyze:', options=df['Unit_Code'].unique(), default=df['Unit_Code'].unique())
    df = df[df['Unit_Code'].isin(units)]

    include_holds = st.checkbox('Consider Holds as unavailable?', value=True)
    if not include_holds: df = df[~df['Booking_Number'].str.startswith('HLD')]

    st.divider()

    df = df.sort_values(["Unit_Code", "Arrival"])
    df["Prev_Departure"] = df.groupby("Unit_Code")["Departure"].shift(1)

    gaps = df[df["Prev_Departure"].notna()].copy()
    gaps["Gap_Start"] = gaps["Prev_Departure"]
    gaps["Gap_End"] = gaps["Arrival"]
    gaps["Open_Nights"] = (gaps["Gap_End"] - gaps["Gap_Start"]).dt.days
    gaps = gaps[gaps["Open_Nights"] > 0][["Unit_Code","Gap_Start","Gap_End","Open_Nights"]]
    gaps = gaps.sort_values(["Unit_Code", "Gap_Start"])
    
    st.header('Gaps')
    st.dataframe(gaps, hide_index=True)

    st.divider()

    st.header('Filter')
    filter = st.selectbox('Filter by:', options=['Gap Length', 'Contains Date'])

    match filter:

        case 'Contains Date':
            date = st.date_input('Show gaps that contain date:', value=gaps['Gap_Start'].min())
            do_adjust = st.checkbox('Adjust Open_Nights to reflect the selected date as the Gap_Start date?', value=False)

            filtered_gaps = gaps.copy()

            if do_adjust:
                filtered_gaps['Gap_Start'] = pd.to_datetime(date)
                filtered_gaps['Open_Nights'] = (filtered_gaps['Gap_End'] - pd.to_datetime(date)).dt.days
                filtered_gaps = filtered_gaps[filtered_gaps['Open_Nights'] > 0]

            filtered_gaps = filtered_gaps[(filtered_gaps['Gap_Start'] <= pd.to_datetime(date)) & (filtered_gaps['Gap_End'] > pd.to_datetime(date))]

        case 'Gap Length':
            max_gap = st.slider('Show gaps with length in between:', value=(2,4), min_value=1, max_value=int(gaps['Open_Nights'].max()))
            filtered_gaps = gaps[(gaps['Open_Nights'] >= max_gap[0]) & (gaps['Open_Nights'] <= max_gap[1])]

        case _:
            pass

    st.dataframe(filtered_gaps, hide_index=True)