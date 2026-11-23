# Instructions for setting up an MQTT server to connect the hub to the nodes

## General details

The system requires an MQTT server to connect the backend software with the nodes. This guide will cover setting up such a server with Eclipse Mosquitto, a popular open source option for an MQTT message broker that is available on both Windows and Linux. If another message broker is desired, the necessary information is as follows:
- Communications port: 1883
- Anonymous connections should be allowed

## Mosquitto setup instructions

### Windows 11

First, install the appropriate Eclipse Mosquitto release from the official website. At the time of writing, this is https://mosquitto.org/.
The default settings are ok for this project.

After installing the software in the desired folder via the intall wizard, you can optionally add the program to your 'Path' system variable in order to make it globally visible in the command prompt. One way to do this is as follows:
- In the File Explorer, navigate the folder that Eclipse Mosquitto was installed in
- Copy the address by left-clicking the address bar and selecting the 'Copy Address as Text' option.
- Now open the Search tool, look up 'Edit the system environment variables', and open it.
- In the resulting 'System Properties' window, click on the 'Environment Variables' button under the 'Advanced' tab
- Find the 'Path' variable under the 'System variables' section and double-cllick to edit it.
- Press the 'New' button and paste the copied address into the text box that appears.
- Press 'Ok'to finish. Note: You may need to restart the Command Line by closing and re-opening it before this change registers.

To make Mosquitto able to connect with external devices the configuration file needs to be altered:
- In the File Explorer, navigate the folder that Eclipse Mosquitto was installed in
- Open `Mosquitto.conf` in a text editor.
- Paste the following lines at the bottom of the file:
allow_anonymous true
listener 1883 
- This allows external devices to connect through port 1883 without providing an username.
- If Mosquitto is running, it will need to be restarted for these changes to take effect.

In addition, Windows' firewall is likely to prevent external devices from connecting. To solve this, follow these steps:
- Navigate to 'Windows Defender Firewall with Advanced Security' (Settings > Privacy & Security > Firewall & network protection > Advanced settings).
- Click on the 'Inbound Rules' tab and select 'New Rule...'.
- Select 'Port' as the rule type and click 'Next >'.
- Select the 'TCP' option and the 'Specific local ports:' option, filling in '1883' as the port number, and click 'Next >'.
- Select 'Allow the connection' and click 'Next >'.
- In the 'Profile' section it, leave all three of the options ('Domain', 'Private', and 'Public') selected and click 'Next >'.
    - Windows' Mobile hotspot feature is treated as a public network by default, so disabling the 'Public' option will cause complications.
- The 'Name' section does not matter for functionality but it is recommended to opt for a descriptive name along the lines of 'MQTT Port 1883'.
- Click on 'Finish' and the firewall adjustement should be complete.

Finally, Mosquitto needs to be (re)started. If the 'Service' option was left enabled during installation doing this is simple:
- Open the Search tool, look up 'Services', and open it.
- Find 'Mosquitto Broker' in the list.
- Left-click on it and select either the 'start' or 'restart' option depending on which is currently applicable .

### Linux (performed in Debian 13)

Most Linux distributions are likely to be able to install Eclipse Mosquitto by simply running the following command:
sudo apt install mosquitto mosquitto-clients

However, if this does not work it is still possible to install the appropriate Eclipse Mosquitto release from the official website. At the time of writing, this is https://mosquitto.org/.

After installing, modify `mosquitto.conf`, which is likely to be found in '\etc\mosquitto' to contain the following lines:
allow_anonymous true
listener 1883 
- This allows external devices to connect through port 1883 without providing an username.

Linux distributions don't tend to come with a firewall, but if a firewall is present you will likely need to create an exception in order to allow Mosquitto to connect with external devices.

Finally, start mosquitto and ensure it starts on boot with the following commands:
sudo systemctl start mosquitto
sudo systemctl enable mosquitto
