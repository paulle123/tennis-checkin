Tennis Check-in: project documentation
Jan 1, 2027 · @Pavlo Vysotin
Tennis Check-in replaces the paper attendance list: an admin uploads the roster from Excel, a coach marks who came, and the day’s attendance downloads as an Excel file. It runs in a web browser on a phone or computer. This document describes version 1, which is in development.
Users and access
Only two kinds of people can log in: admins and coaches. There is no registration page, so parents and children cannot create an account or see the list.
Action	Admin	Coach	Not logged in
See the children’s list	Yes	Yes	No
Mark attendance and press Finish	Yes	Yes	No
Add a child	Yes	Yes	No
Download today’s attendance	Yes	Yes	No
Download attendance for an earlier day	Yes	No	No
Upload the roster from Excel	Yes	No	No
The developer creates every account and resets forgotten passwords. Each person gets their own name and password.
How a day works
1.  The admin uploads the roster as an Excel file. This is needed only when the list changes.
2.  The app shows who will be added and who will be hidden, and the admin confirms before anything is saved.
3.  The coach logs in on a phone and sees today’s list for the Academy group.
4.  The coach taps each child who is present. Everyone starts as absent.
5.  The coach presses Finish, and the attendance is saved for that date.
6.  The admin or the coach downloads the day’s Excel file.
If a child is not on the list, the coach taps Add child and enters a name and, if known, a UTR. The child is saved to the roster and marked present. The admin sees the child in the list and in the day’s Excel file.
If a coach made a mistake, they correct the list and press Finish again the same day. The new version replaces the old one, so a child never appears twice for one date.
From Friday to Sunday the coach sees “No practice today” and cannot record attendance.
Version 1 has one group, Academy, which meets Monday to Thursday from 4:30 to 7:00 PM, and one check-in per day. More groups and reading a roster from a photo are left for later versions.
Excel files
The roster needs one column, Name; UTR (Universal Tennis Rating) is optional. The format will be adjusted to the club’s own file once a sample is available.
Roster upload (.xlsx or .csv, first sheet, headers in the first row)
Column	Required	Example
Name	Yes	Mia Carter
UTR	No	3.42
• A new name is added to the list.
• A name already on the list stays, with its attendance history.
• A name missing from the new file is hidden from check-in, and its history is kept.
• A file with no Name column, a repeated name or an invalid UTR is rejected with a message naming the problem. Nothing is saved.
Attendance download (one file per day, one row per child)
Date	Group	Name	UTR	Present
2027-01-04	Academy	Mia Carter	3.42	Yes
2027-01-04	Academy	Leo Navarro	4.15	No
The names in these examples are fictional.
Children’s data
Real names go into the app only after the club gives permission. Until then it runs on fictional names.
• Stored: name, UTR if known, attendance by date, and who added the child.
• Not stored: birth dates, addresses, phone numbers, parents’ contacts, medical or payment details. Extra columns in an uploaded file are ignored.
• Access: every page with children’s names requires a login, and every download checks it again.
• Passwords: saved only as hashes, so nobody can read them, including the developer.
• Connection: the live site works over HTTPS only.
• Source code: the code is public on GitHub; rosters, attendance files and the database are never put there.
• Removal: the club can ask for one child’s data, or all of it, to be deleted at any time.
Technical design
The app is a small Flask server with a SQLite database, hosted on Fly.io. The server reads and writes the Excel files with openpyxl.
Page	Address	Who
Log in	/login	Everyone
Log out	POST /logout	Logged-in users
Check-in list	/	Admin, coach
Save attendance (Finish)	POST /checkin	Admin, coach
Add child	POST /kids	Admin, coach
Download a day’s file	/export/<date>	Admin; coach for today only
Roster upload and preview	/admin/roster	Admin
Table	Fields	Rule
users	name, password_hash, role	Role is admin or coach; names are unique
kids	name, utr, active, added_by	Hidden children have active = 0 and are not deleted; added_by is the user who added the child
attendance	kid_id, day, present, checked_by	One row per child per day
• The server checks the role on every request. Hiding a button is not protection.
• Finish saves the whole list in one transaction: all of it or none of it.
• “Today” is the date in US Central time, set by the server.
• All forms carry a CSRF token, and repeated failed logins are slowed down.
• The database sits on a persistent volume, so it survives updates of the app.
Acceptance checklist
Version 1 is ready when every item passes on the live site, on a phone, with fictional names.
[ ] An admin and a coach can each log in; a wrong password is refused
[ ] Without a login, the list, the upload page and the download link all lead to the login page
[ ] There is no way to register
[ ] A coach who opens the upload address directly is refused
[ ] An uploaded roster shows a preview, then appears in check-in
[ ] A broken or wrong file shows a clear message and changes nothing
[ ] Finish saves the list, and it is still there after closing the browser
[ ] Pressing Finish twice leaves one row per child
[ ] The downloaded file opens in Excel and matches the screen
[ ] Attendance is still there after the app is updated
[ ] A backup of the database has been restored once as a test
Questions for the club administrator
1.  Could we see the Excel file you print for the groups, with the names removed?
2.  What do you do with the attendance list after practice, and which columns do you need?
3.  May the app store the children’s names, and who at the club approves that?
4.  How long should attendance be kept?
5.  Could one group try the app for a week, with the paper list kept alongside?