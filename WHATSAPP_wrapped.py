import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import re
from collections import Counter
import emoji
import warnings
from io import StringIO, BytesIO

# Suppress warnings
warnings.filterwarnings('ignore')

# Set style for better looking plots
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (6, 3)
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'DejaVu Sans']

def parse_whatsapp_chat(text):
    """Parse WhatsApp chat export into a structured DataFrame."""
    lines = text.split('\n')
    data = []
    current_sender = ''
    current_datetime = {}
    current_message = ''
    
    # Updated regex to support both 2-digit and 4-digit years
    message_regex = r'^(\d{2})\/(\d{2})\/(\d{2,4}),\s+(\d{1,2}):(\d{2})\s+(am|pm)\s+-\s+([^:]+):\s*(.*)$'

# def parse_whatsapp_chat(text):
#     """Parse WhatsApp chat export into a structured DataFrame."""
#     lines = text.split('\n')
#     data = []
#     current_sender = ''
#     current_datetime = {}
#     current_message = ''
    
#     message_regex = r'^(\d{2})\/(\d{2})\/(\d{4}),\s+(\d{1,2}):(\d{2})\s+(am|pm)\s+-\s+([^:]+):\s*(.*)$'
    
    for line in lines:
        line = line.strip()
        
        if not line or 'end-to-end encrypted' in line.lower():
            continue
        
        match = re.match(message_regex, line, re.IGNORECASE)
        
        if match:
            if current_sender and current_datetime:
                data.append({
                    'date': current_datetime['day'],
                    'month': current_datetime['month'],
                    'year': current_datetime['year'],
                    'hour': current_datetime['hour'],
                    'minute': current_datetime['minute'],
                    'ampm': current_datetime['ampm'].lower(),
                    'sender': current_sender,
                    'message': current_message.strip()
                })
            
            day, month, year, hour, minute, ampm, sender, message = match.groups()
            
            current_sender = sender.strip()
            current_datetime = {
                'day': day,
                'month': month,
                'year': year,
                'hour': hour,
                'minute': minute,
                'ampm': ampm
            }
            current_message = message.strip()
            
        elif line and current_sender and current_datetime:
            current_message += '\n' + line
    
    if current_sender and current_datetime:
        data.append({
            'date': current_datetime['day'],
            'month': current_datetime['month'],
            'year': current_datetime['year'],
            'hour': current_datetime['hour'],
            'minute': current_datetime['minute'],
            'ampm': current_datetime['ampm'].lower(),
            'sender': current_sender,
            'message': current_message.strip()
        })
    
    return pd.DataFrame(data)

def prepare_dataframe(df):
    """Prepare DataFrame with datetime and additional columns."""
    df['year'] = df['year'].apply(lambda x: '20' + x if len(x) == 2 else x)
    df['date'] = df['date'].astype(str).str.zfill(2)
    df['month'] = df['month'].astype(str).str.zfill(2)
    df['year'] = df['year'].astype(str)
    df['hour'] = df['hour'].astype(str).str.zfill(2)
    df['minute'] = df['minute'].astype(str).str.zfill(2)
    df['ampm'] = df['ampm'].astype(str).str.strip().str.lower()
    
    df['datetime'] = pd.to_datetime(
        df['date'] + '/' + df['month'] + '/' + df['year'] + ' ' + 
        df['hour'] + ':' + df['minute'] + ' ' + df['ampm'],
        format='%d/%m/%Y %I:%M %p'
    )
    
    df['hour_24'] = df['datetime'].dt.hour
    df['full_date'] = df['datetime'].dt.date
    df['day_of_week'] = df['datetime'].dt.day_name()
    
    return df

def generate_analysis(df, exclude_sender=None):
    """Generate all analysis visualizations."""
    
    # Filter out excluded sender if specified
    if exclude_sender:
        df_filtered = df[df['sender'] != exclude_sender].copy()
    else:
        df_filtered = df.copy()
    
    figures = []
    
    # 1. Messages per sender
    st.subheader("1. Total Messages Per Sender")
    sender_counts = df['sender'].value_counts()
    
    fig1, ax1 = plt.subplots(figsize=(8, 5))
    sender_counts.plot(kind='bar', color=['#25D366', '#075E54'], ax=ax1)
    ax1.set_title('Total Messages Sent by Each Sender', fontsize=16, fontweight='bold')
    ax1.set_xlabel('Sender', fontsize=12)
    ax1.set_ylabel('Number of Messages', fontsize=12)
    plt.xticks(rotation=45)
    for i, v in enumerate(sender_counts.values):
        ax1.text(i, v + 5, str(v), ha='center', fontweight='bold')
    plt.tight_layout()
    st.pyplot(fig1)
    figures.append(('1_messages_per_sender.png', fig1))
    
    # 2. Messages per year
    st.subheader(f"2. Messages Per Year{' (Excluding ' + exclude_sender + ')' if exclude_sender else ''}")
    yearly_counts = df_filtered.groupby('year').size()
    
    fig2, ax2 = plt.subplots(figsize=(10, 6))
    yearly_counts.plot(kind='bar', color='#25D366', ax=ax2)
    ax2.set_title(f'Messages Per Year{" (Excluding " + exclude_sender + ")" if exclude_sender else ""}', 
                  fontsize=16, fontweight='bold')
    ax2.set_xlabel('Year', fontsize=12)
    ax2.set_ylabel('Number of Messages', fontsize=12)
    plt.xticks(rotation=0)
    for i, v in enumerate(yearly_counts.values):
        ax2.text(i, v + 1, str(v), ha='center', fontweight='bold')
    plt.tight_layout()
    st.pyplot(fig2)
    st.write(yearly_counts)
    figures.append(('2_messages_per_year.png', fig2))
    
    # 3. Messages per month
    st.subheader(f"3. Messages Per Month{' (Excluding ' + exclude_sender + ')' if exclude_sender else ''}")
    monthly_counts = df_filtered.groupby('month').size()
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 
                   'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    
    fig3, ax3 = plt.subplots(figsize=(12, 6))
    ax3.bar(range(1, 13), [monthly_counts.get(str(i).zfill(2), 0) for i in range(1, 13)], 
            color='#34B7F1')
    ax3.set_title(f'Messages Per Month{" (Excluding " + exclude_sender + ")" if exclude_sender else ""}', 
                  fontsize=16, fontweight='bold')
    ax3.set_xlabel('Month', fontsize=12)
    ax3.set_ylabel('Number of Messages', fontsize=12)
    ax3.set_xticks(range(1, 13))
    ax3.set_xticklabels(month_names)
    plt.tight_layout()
    st.pyplot(fig3)
    figures.append(('3_messages_per_month.png', fig3))
    
    # 4. Messages per date of month
    st.subheader(f"4. Messages Per Date (1-31){' (Excluding ' + exclude_sender + ')' if exclude_sender else ''}")
    date_counts = df_filtered['date'].astype(int).value_counts().sort_index()
    
    fig4, ax4 = plt.subplots(figsize=(14, 6))
    ax4.bar(range(1, 32), [date_counts.get(i, 0) for i in range(1, 32)], 
            color='#DCF8C6')
    ax4.set_title(f'Messages Per Date of Month (1-31){" (Excluding " + exclude_sender + ")" if exclude_sender else ""}', 
                  fontsize=16, fontweight='bold')
    ax4.set_xlabel('Date', fontsize=12)
    ax4.set_ylabel('Number of Messages', fontsize=12)
    ax4.set_xticks(range(1, 32))
    plt.tight_layout()
    st.pyplot(fig4)
    figures.append(('4_messages_per_date.png', fig4))
    
    # 5. Messages per hour
    st.subheader(f"5. Messages Per Hour{' (Excluding ' + exclude_sender + ')' if exclude_sender else ''}")
    hourly_counts = df_filtered['hour_24'].value_counts().sort_index()
    
    fig5, ax5 = plt.subplots(figsize=(14, 6))
    ax5.bar(range(0, 24), [hourly_counts.get(i, 0) for i in range(0, 24)], 
            color='#128C7E')
    ax5.set_title(f'Messages Per Hour{" (Excluding " + exclude_sender + ")" if exclude_sender else ""}', 
                  fontsize=16, fontweight='bold')
    ax5.set_xlabel('Hour of Day', fontsize=12)
    ax5.set_ylabel('Number of Messages', fontsize=12)
    ax5.set_xticks(range(0, 24))
    ax5.grid(axis='y', alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig5)
    figures.append(('5_messages_per_hour.png', fig5))
    
    # 6. Most active time slots
    st.subheader(f"6. Most Active Time Slots{' (Excluding ' + exclude_sender + ')' if exclude_sender else ''}")
    
    def get_time_slot(hour):
        if 5 <= hour < 12:
            return 'Morning (5AM-12PM)'
        elif 12 <= hour < 17:
            return 'Afternoon (12PM-5PM)'
        elif 17 <= hour < 21:
            return 'Evening (5PM-9PM)'
        else:
            return 'Night (9PM-5AM)'
    
    df_filtered['time_slot'] = df_filtered['hour_24'].apply(get_time_slot)
    time_slot_counts = df_filtered['time_slot'].value_counts()
    
    fig6, ax6 = plt.subplots(figsize=(10, 6))
    colors = ['#FFD93D', '#FF6B6B', '#4ECDC4', '#95E1D3']
    time_slot_counts.plot(kind='bar', color=colors, ax=ax6)
    ax6.set_title(f'Most Active Time Slots{" (Excluding " + exclude_sender + ")" if exclude_sender else ""}', 
                  fontsize=16, fontweight='bold')
    ax6.set_xlabel('Time Slot', fontsize=12)
    ax6.set_ylabel('Number of Messages', fontsize=12)
    plt.xticks(rotation=45)
    for i, v in enumerate(time_slot_counts.values):
        ax6.text(i, v + 5, str(v), ha='center', fontweight='bold')
    plt.tight_layout()
    st.pyplot(fig6)
    st.write(time_slot_counts)
    figures.append(('6_active_time_slots.png', fig6))
    
    # 7. Most chattiest days
    st.subheader("7. Top 10 Most Chattiest Days")
    chattiest_day = df['full_date'].value_counts().head(10)
    
    fig7, ax7 = plt.subplots(figsize=(12, 6))
    chattiest_day.plot(kind='bar', color='#FF6B9D', ax=ax7)
    ax7.set_title('Top 10 Most Chattiest Days', fontsize=16, fontweight='bold')
    ax7.set_xlabel('Date', fontsize=12)
    ax7.set_ylabel('Number of Messages', fontsize=12)
    plt.xticks(rotation=45)
    for i, v in enumerate(chattiest_day.values):
        ax7.text(i, v + 1, str(v), ha='center', fontweight='bold')
    plt.tight_layout()
    st.pyplot(fig7)
    figures.append(('7_chattiest_days.png', fig7))
    
    # 8. First message by each sender
    st.subheader("8. First Message by Each Sender")
    first_messages = []
    for sender in df['sender'].unique():
        sender_df = df[df['sender'] == sender]
        first_msg_idx = sender_df['datetime'].idxmin()
        first_msg = sender_df.loc[first_msg_idx]
        first_messages.append({
            'Sender': sender,
            'Date & Time': first_msg['datetime'],
            'Message': first_msg['message'][:100] + ('...' if len(first_msg['message']) > 100 else '')
        })
    
    first_msg_df = pd.DataFrame(first_messages)
    st.dataframe(first_msg_df, width="content")
    
    
    # 9. Last message by each sender
    st.subheader("9. Last Message by Each Sender")
    last_messages = []
    for sender in df['sender'].unique():
        sender_df = df[df['sender'] == sender]
        last_msg_idx = sender_df['datetime'].idxmax()
        last_msg = sender_df.loc[last_msg_idx]
        last_messages.append({
            'Sender': sender,
            'Date & Time': last_msg['datetime'],
            'Message': last_msg['message'][:100] + ('...' if len(last_msg['message']) > 100 else '')
        })
    
    last_msg_df = pd.DataFrame(last_messages)
    st.dataframe(last_msg_df, width="content")
    
    
    # 10. Deleted messages
    st.subheader("10. Deleted Messages by Each Sender")
    df['is_deleted'] = df['message'].str.contains('This message was deleted|You deleted this message', 
                                                   case=False, na=False, regex=True)
    deleted_counts = df[df['is_deleted']].groupby('sender').size()
    all_senders = df['sender'].unique()
    deleted_data = pd.Series({sender: deleted_counts.get(sender, 0) for sender in all_senders})
    
    fig10, ax10 = plt.subplots(figsize=(10, 6))
    deleted_data.plot(kind='bar', color='#E74C3C', ax=ax10)
    ax10.set_title('Deleted Messages by Each Sender', fontsize=16, fontweight='bold')
    ax10.set_xlabel('Sender', fontsize=12)
    ax10.set_ylabel('Number of Deleted Messages', fontsize=12)
    plt.xticks(rotation=45)
    for i, v in enumerate(deleted_data.values):
        ax10.text(i, v + 0.5, str(v), ha='center', fontweight='bold')
    plt.tight_layout()
    st.pyplot(fig10)
    st.write(deleted_data)
    figures.append(('10_deleted_messages.png', fig10))
    
    # 11. Edited messages
    st.subheader("11. Edited Messages by Each Sender")
    df['is_edited'] = df['message'].str.contains('<This message was edited>', 
                                                  case=False, na=False, regex=False)
    edited_counts = df[df['is_edited']].groupby('sender').size()
    edited_data = pd.Series({sender: edited_counts.get(sender, 0) for sender in all_senders})
    
    fig11, ax11 = plt.subplots(figsize=(10, 6))
    edited_data.plot(kind='bar', color='#F39C12', ax=ax11)
    ax11.set_title('Edited Messages by Each Sender', fontsize=16, fontweight='bold')
    ax11.set_xlabel('Sender', fontsize=12)
    ax11.set_ylabel('Number of Edited Messages', fontsize=12)
    plt.xticks(rotation=45)
    for i, v in enumerate(edited_data.values):
        ax11.text(i, v + 0.5, str(v), ha='center', fontweight='bold')
    plt.tight_layout()
    st.pyplot(fig11)
    st.write(edited_data)
    figures.append(('11_edited_messages.png', fig11))
    
    # 12. Media messages
    st.subheader("12. Media Messages by Each Sender")
    df['is_media'] = df['message'].str.contains('<Media omitted>', case=False, na=False)
    media_counts = df[df['is_media']].groupby('sender').size()
    media_data = pd.Series({sender: media_counts.get(sender, 0) for sender in all_senders})
    
    fig12, ax12 = plt.subplots(figsize=(10, 6))
    media_data.plot(kind='bar', color='#9B59B6', ax=ax12)
    ax12.set_title('Media Messages Sent by Each Sender', fontsize=16, fontweight='bold')
    ax12.set_xlabel('Sender', fontsize=12)
    ax12.set_ylabel('Number of Media Messages', fontsize=12)
    plt.xticks(rotation=45)
    for i, v in enumerate(media_data.values):
        ax12.text(i, v + 0.5, str(v), ha='center', fontweight='bold')
    plt.tight_layout()
    st.pyplot(fig12)
    st.write(media_data)
    figures.append(('12_media_messages.png', fig12))
    
    # 13. Emoji analysis (FIXED)
    st.subheader("13. Top 10 Emojis Used by Each Sender")
    
    def extract_emojis(text):
        return [c for c in str(text) if c in emoji.EMOJI_DATA]
    
    df['emojis'] = df['message'].apply(extract_emojis)
    
    emoji_data = []
    for sender in df['sender'].unique():
        sender_msgs = df[df['sender'] == sender]
        all_emojis = []
        for emoji_list in sender_msgs['emojis']:
            all_emojis.extend(emoji_list)
        emoji_counts = Counter(all_emojis)
        for emoji_char, count in emoji_counts.items():
            emoji_data.append({'sender': sender, 'emoji': emoji_char, 'count': count})
    
    emoji_df = pd.DataFrame(emoji_data)
    
    if len(emoji_df) > 0:
        top_emojis = emoji_df.groupby('emoji')['count'].sum().sort_values(ascending=False).head(10)
        st.write("Top 10 Most Used Emojis:")
        st.write(top_emojis)
        
        # FIXED: Properly align emojis with their counts
        top_emoji_list = top_emojis.index.tolist()
        sender_emoji_data = emoji_df[emoji_df['emoji'].isin(top_emoji_list)]
        
        # Create pivot table with emojis in the SAME ORDER as top_emojis
        pivot_data = sender_emoji_data.pivot_table(
            index='emoji', columns='sender', values='count', fill_value=0
        )
        # Reindex to maintain the correct order
        pivot_data = pivot_data.reindex(top_emoji_list)
        
        fig8, ax8 = plt.subplots(figsize=(14, 7))
        pivot_data.plot(kind='bar', width=0.8, ax=ax8)
        ax8.set_title('Top 10 Emojis Used by Each Sender', fontsize=16, fontweight='bold')
        ax8.set_xlabel('Emoji', fontsize=14)
        ax8.set_ylabel('Count', fontsize=12)
        ax8.legend(title='Sender', fontsize=11)
        ax8.set_xticklabels(top_emoji_list, rotation=0, fontsize=20)
        plt.tight_layout()
        st.pyplot(fig8)
        figures.append(('13_emoji_usage.png', fig8))
        
        st.write("\nDetailed Emoji Usage by Sender:")
        for sender in df['sender'].unique():
            sender_emojis = emoji_df[emoji_df['sender'] == sender].sort_values('count', ascending=False).head(5)
            st.write(f"\n**{sender}'s Top 5 Emojis:**")
            for _, row in sender_emojis.iterrows():
                st.write(f"  {row['emoji']} - {row['count']} times")
    else:
        st.info("No emojis found!")
    
    # 14. Average message length
    st.subheader("14. Average Message Length by Sender")
    df['msg_length'] = df['message'].str.len()
    avg_length = df.groupby('sender')['msg_length'].mean()
    
    fig14, ax14 = plt.subplots(figsize=(10, 6))
    avg_length.plot(kind='bar', color='#3498DB', ax=ax14)
    ax14.set_title('Average Message Length by Sender', fontsize=16, fontweight='bold')
    ax14.set_xlabel('Sender', fontsize=12)
    ax14.set_ylabel('Average Characters', fontsize=12)
    plt.xticks(rotation=45)
    for i, v in enumerate(avg_length.values):
        ax14.text(i, v + 2, f'{v:.1f}', ha='center', fontweight='bold')
    plt.tight_layout()
    st.pyplot(fig14)
    st.write(avg_length)
    figures.append(('14_avg_message_length.png', fig14))
    
    # 15. Messages by day of week
    st.subheader(f"15. Messages by Day of Week{' (Excluding ' + exclude_sender + ')' if exclude_sender else ''}")
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    day_counts = df_filtered['day_of_week'].value_counts().reindex(day_order, fill_value=0)
    
    fig15, ax15 = plt.subplots(figsize=(12, 6))
    day_counts.plot(kind='bar', color='#1ABC9C', ax=ax15)
    ax15.set_title(f'Messages by Day of Week{" (Excluding " + exclude_sender + ")" if exclude_sender else ""}', 
                   fontsize=16, fontweight='bold')
    ax15.set_xlabel('Day of Week', fontsize=12)
    ax15.set_ylabel('Number of Messages', fontsize=12)
    plt.xticks(rotation=45)
    for i, v in enumerate(day_counts.values):
        ax15.text(i, v + 1, str(v), ha='center', fontweight='bold')
    plt.tight_layout()
    st.pyplot(fig15)
    figures.append(('15_messages_by_day_of_week.png', fig15))
    
    return figures

def convert_df_to_csv(df):
    """Convert DataFrame to CSV format"""
    return df.to_csv(index=False).encode('utf-8')

def save_figures_to_zip(figures):
    """Save all figures to a zip file"""
    import zipfile
    
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for filename, fig in figures:
            img_buffer = BytesIO()
            fig.savefig(img_buffer, format='png', dpi=300, bbox_inches='tight')
            img_buffer.seek(0)
            zip_file.writestr(filename, img_buffer.getvalue())
    
    zip_buffer.seek(0)
    return zip_buffer

# Streamlit App
st.set_page_config(
    page_title="WhatsApp Chat Analyzer",
    page_icon="💬",
    layout="wide"
)

# Sidebar
with st.sidebar:
    st.title("💬 Chat Analyzer")
    st.markdown("---")
    
    # File uploader
    st.subheader("📁 Upload File")
    uploaded_file = st.file_uploader(
        "Choose a WhatsApp chat .txt file",
        type=['txt'],
        help="Export your chat from WhatsApp and upload the .txt file here"
    )
    
    st.markdown("---")
    
    # How to export instructions
    with st.expander("📖 How to export chat"):
        st.markdown("""
        **Android:**
        1. Open WhatsApp chat
        2. Tap ⋮ → More → Export chat
        3. Choose Without media
        
        **iOS:**
        1. Open WhatsApp chat
        2. Tap contact/group name
        3. Export Chat → Without Media
        """)
    
    st.markdown("---")

# Main content
st.title("💬 WhatsApp Wrapped")
st.markdown("Analyze your WhatsApp conversations with detailed insights and visualizations")

if uploaded_file is not None:
    text_content = uploaded_file.read().decode('utf-8')
    
    with st.spinner('Parsing chat messages...'):
        df = parse_whatsapp_chat(text_content)
    
    if len(df) > 0:
        st.success(f"✅ Successfully parsed **{len(df)}** messages!")
        
        # Prepare dataframe
        df = prepare_dataframe(df)
        
        # Sidebar action buttons
        with st.sidebar:
            st.subheader("📥 Download CSV")
            csv = convert_df_to_csv(df)
            st.download_button(
                label="💾 Download CSV",
                data=csv,
                file_name='whatsapp_chat_parsed.csv',
                mime='text/csv',
                width="content"
            )
            
            st.markdown("---")
            
            st.subheader("📊 Generate Analysis")
            all_senders = df['sender'].unique().tolist()
            exclude_sender = st.selectbox(
                "Exclude sender (optional)",
                options=['None'] + all_senders,
                index=0
            )
            
            analyze_button = st.button(
                "🚀 Generate Analysis", 
                type="primary",
                width="content"
            )
            
            if analyze_button:
                st.session_state.analyze_triggered = True
                st.session_state.exclude_sender = exclude_sender
        
        # Display statistics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("📨 Total Messages", len(df))
        
        with col2:
            st.metric("👥 Unique Senders", df['sender'].nunique())
        
        with col3:
            date_range = f"{df['date'].min()}/{df['month'].min()}/{df['year'].min()}"
            st.metric("📅 Start Date", date_range)
        
        with col4:
            date_range = f"{df['date'].max()}/{df['month'].max()}/{df['year'].max()}"
            st.metric("📅 End Date", date_range)
        
        st.markdown("---")
        
        # Generate analysis if button clicked
        if st.session_state.get('analyze_triggered', False):
            exclude = None if st.session_state.exclude_sender == 'None' else st.session_state.exclude_sender
            
            with st.spinner('Generating analysis... This may take a moment.'):
                figures = generate_analysis(df, exclude)
            
            st.success("✅ Analysis complete!")
            
            # Download all figures as zip
            with st.sidebar:
                st.markdown("---")
                zip_buffer = save_figures_to_zip(figures)
                st.download_button(
                    label="📦 Download All Graphs (ZIP)",
                    data=zip_buffer,
                    file_name='whatsapp_analysis_graphs.zip',
                    mime='application/zip',
                    width="content"
                )
        
        # Preview data
        st.markdown("---")
        st.subheader("📋 Data Preview")
        st.dataframe(df.head(50), width="content")
        
    else:
        st.error("❌ No messages could be parsed. Please check the file format.")
        st.info("💡 Make sure your file is a WhatsApp chat export in the format: DD/MM/YYYY, HH:MM am/pm - Sender: Message")

else:
    # Welcome screen
    st.info("👈 Upload a WhatsApp chat export file from the sidebar to get started")
    
    # Feature highlights
    st.markdown("### ✨ Features")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        **📊 Comprehensive Analysis**
        - Message statistics
        - Time-based patterns
        - Sender comparisons
        """)
    
    with col2:
        st.markdown("""
        **🎨 Visual Insights**
        - 15+ different charts
        - Emoji usage analysis
        - Activity heatmaps
        """)
    
    with col3:
        st.markdown("""
        **💾 Export Options**
        - Download parsed CSV
        - Download all graphs
        - Customizable filters
        """)