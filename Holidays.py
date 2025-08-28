import requests
import datetime
import sqlalchemy
from sqlalchemy import text
import json
import pandas as pd

class HolidaysTable:
    def __init__(self, from_year, to_year, state):
        self.from_year = from_year
        self.to_year = to_year
        self.state = state
        self.df = pd.DataFrame()

    
    def fetch_holidays(self):
        for year in range(self.from_year, self.to_year + 1):
            response = requests.get('https://date.nager.at/api/v3/publicholidays/'+ str(year) +'/US')
            self.df = pd.concat([self.df, pd.DataFrame(response.json())])


    def organize_holidays_response(self):
        self.df = self.df.rename(columns={'localName': 'Comment', 'types':'Type', 'date': 'Date','counties':'States'})
        self.df['Date'] = pd.to_datetime(self.df['Date'])
        self.df['Day'] = self.df['Date'].dt.strftime('%A')
        self.df['States'] = self.df['States'].fillna('All')
        self.df = self.df[['Date', 'Day', 'Type', 'Comment', 'States', 'global']]
        self.df = self.df[self.df['Type'].apply(lambda x: 'Public' in x)]
        self.df['Type'] = 'PH'
        

    def state_filter(self):
        self.df = self.df[self.df['States'].apply(lambda x: x == 'All' or 'US-' + self.state in x)] 
        self.df['States'] = self.state


    def add_missing_days(self):
        date = str(self.from_year) + '-01-01'
        date = datetime.datetime.strptime(date, '%Y-%m-%d').date()
        
        while date.year <= self.to_year:
            if pd.Timestamp(date) not in self.df['Date'].values:
                day = date.strftime('%A')
                if day in ['Saturday', 'Sunday']:
                    self.df.loc[len(self.df)] = [date, day, 'WE', 'Weekend', self.state , True]
                else:
                    self.df.loc[len(self.df)] = [date, day, 'WD', 'Working Day', self.state, '--']   
            date += datetime.timedelta(days=1)   
        self.df['Date'] = pd.to_datetime(self.df['Date']).dt.strftime('%Y-%m-%d')
        self.df.sort_values(by='Date', inplace=True)
        self.df.reset_index(drop=True, inplace=True)
        self.df.to_csv('finalHolidays.csv', index=False)


    def to_sql(self):
        self.df['States'] = self.df['States'].apply(json.dumps)
        engine = sqlalchemy.create_engine('mysql+mysqlconnector://zyadAshraf:password@localhost/holidays')
        with engine.connect() as conn:
            conn.execute(text("DROP TABLE IF EXISTS finalholidays;"))
            conn.commit()
            self.df.to_sql(
            name='finalholidays',
            con=engine,
            if_exists='replace',
            index=False,
        )
            


df = HolidaysTable(2015, 2026, 'NY')
df.fetch_holidays()
df.organize_holidays_response()
df.state_filter()
df.add_missing_days()
df.to_sql()





