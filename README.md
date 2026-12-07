# Gifts Portal Management System (GPMS) - Steps to Run

Anyone can run this website on their own device with their own free MongoDB Atlas database. Follow the steps in order.

1. **Install Python 3** from https://www.python.org/downloads/. On Windows, tick **Add Python to PATH** during the install.

2. **Install VS Code** from https://code.visualstudio.com/.

3. **Download the project.** On the GitHub page click the green **Code** button, then **Download ZIP**, and unzip it.

4. **Open the project.** In VS Code choose **File, Open Folder** and select the project folder.

5. **Open a terminal** in VS Code: **Terminal, New Terminal**.

6. **Create a virtual environment.**

   Mac or Linux:
   ```
   python3 -m venv .venv
   ```
   Windows:
   ```
   python -m venv .venv
   ```

7. **Activate it.**

   Mac or Linux:
   ```
   source .venv/bin/activate
   ```
   Windows (Command Prompt):
   ```
   .venv\Scripts\activate
   ```
   You should now see `(.venv)` at the start of the terminal line.

8. **Install the packages.**
   ```
   pip install -r requirements.txt
   ```

9. **Create your free database.** Go to https://www.mongodb.com/cloud/atlas, sign up, and create a free cluster (the M0 option).

10. **Create a database user.** In Atlas open **Database Access**, click **Add New Database User**, choose a username and a password (letters and numbers only), and save. Remember the password.

11. **Allow your device.** In Atlas open **Network Access**, click **Add IP Address**, then **Add Current IP Address**, click **Confirm**, and wait about 2 minutes until the status is **Active**.

12. **Copy your connection string.** In Atlas open **Database**, click **Connect** on your cluster, choose **Drivers**, and copy the string that starts with `mongodb+srv://`. Replace `<password>` with your database user's password (without the `<` `>` brackets).

13. **Create the `.env` file.** Copy the file `.env.example`, rename the copy to exactly `.env`, and fill it in:
    ```
    SECRET_KEY=any-long-random-text
    ADMIN_PASSWORD=choose-an-admin-password
    MONGO_URI=paste-your-connection-string-from-step-12
    MONGO_DB=gpms
    ```
    Save the file. Never upload `.env` to GitHub or share it.

14. **Run the website.**

    Mac or Linux:
    ```
    python3 app.py
    ```
    Windows:
    ```
    python app.py
    ```
    Wait until the terminal shows `Running on http://127.0.0.1:5001`. Five sample gifts are added to your database automatically on the first run.

15. **Open the website** in your browser at http://127.0.0.1:5001

16. **Use the website.**
    - Customer: open a gift, click **Add to cart**, open **Cart**, click **Go to checkout**, enter name, phone and address, and click **Place order**.
    - Admin: click **Admin**, enter your `ADMIN_PASSWORD`, then add or delete gifts and change order status.

17. **Stop and start again.** To stop, click in the terminal and press **Ctrl + C**. To start another day, open the folder and a terminal, repeat step 7 (activate), then repeat step 14 (run).



final deployment link : https://gpms-w633.onrender.com
