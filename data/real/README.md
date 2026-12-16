# SAVINGSTrial.csv
---

A randomised controlled trial to evaluate two interventions to reduce financial consumption and increase savings amongst university students in the UK. Students were randomised in a 1:1:1 allocation ratio to either a Goal-setting intervention, Habit intervention or a Control group for a 12 week period. The trial was evaluated using transactional history data anonymised and collected from participants.


## Description of the data and file structure

The data is in long format with each transaction representing one row for each participant. Participants stem from two Universities (Warwick  University, UK or Monash University, Australia). The data consists of the following variables:

site - a boolean variable to denote which university students were recruited from [1 = Warwick; 0 = Monash]
group - a categorical variable to denote which group participants were allocated [1 = Control; 2 = Habit intervention; 3 = Goal-setting intervention]
id - a unique reference ID for each participants
date - date of transaction
month - a numerical variable to denote which of the three months these transactions fall under
amount - total amount spent in transaction
debit - the amount that was debited back onto the account
credit - the amount that was credited from onto the account
summary - a description of the transaction
balance - the account balance (if data was available - in cases where no account balance was available this is coded as NA for missing)
order - the sequence of transaction
age - the age of the participant (self-reported)
sex - the sex of the participants (self-reported)
degree - the current degree participants were studying at the time of the study
yr - the year of study participants were currently in
toolusage - the frequency participants in the intervention groups used their tools
days - how many days participants transaction history lasted for.
