# Instructions for setting up a network that can connect to the antenna dome nodes

## General details

By default, the system is set up to require a specific network, this is to simplify the implementation and prevent the nodes from broadcasting data on public networks.
The network details are as follows:
- `Name/SSID:`      [[to be decided]]
- `Password:`       [[to be decided]]
- `Hub device IP:`  192.168.137.1

It may be possible to reconfigure the nodes to broadcast on a different network, but the simplest solution is to configure a hotspot from the device acting as the hub, which can be done as follows:

## OS-Specific instructions

### Windows 11

- Enable the 'mobile hotspot' option in 'settings > network & internet > mobile hotspot'.
- Disable the 'power saving' option that appears upon enabling 'mobile hotspot'.
- Edit the name and password to match the ones provided above.

Windows automatically assigns the IP '192.168.137.1' to the hotspot so configuring this is not neccessary.

By default, Windows' mobile hotspot feature is limited to just 8 connected devices. To increase this limit, follow these instructions:
- Open 'Registry Editor'
- Navigate to 'Computer\HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\icssvc\Settings'
- Create a new 'DWORD' (32-bit)
- Rename the new DWORD value to 'WifiMaxPeers'
- Modify WifiMaxPeers' value to up to 128 (in decimal, equivalent to '80' in hexadecimal). Increasing this value beyond this point is likely to cause Windows' mobile hotspot feature to not work at all, meaning a windows system can operate a maximum of 128 concurrent nodes using this connection method.

### Linux (performed in Debian 13)

- open a terminal window and run the 'ip link show' command
- copy the name of your wireless interface (likely something along the lines of 'wlp2s0') 
- run the following commands:
    - 'nmcli con add type wifi ifname `interface name` con-name `Name/SSID` autoconnect no ssid `Name/SSID`'       
        - to create the hotspot network
    - 'nmcli con modify `Name/SSID` 802-11-wireless.mode ap 802-11-wireless.band bg ipv4.method shared'     
        - to configure it into an access point and configure a shared IPv4 net
    - 'nmcli con modify `Name/SSID` ipv4.addresses 192.168.137.1/24'        
        - to ensure that the hub has a static IP that is the same as `Hub device IP`
    - 'nmcli con modify `Name/SSID` wifi-sec.key-mgmt wpa-psk wifi-sec.psk "`Password`"'        
        - to set the password to match `Password`
- activate the hotspot with the 'nmcli con up `Name/SSID`' command

The '/24' subnet mask means that this network can connect to 254 devices. If there are still more connections needed, it may be possible to replace it with a '/23' subnet mask for 510 connections, or even a '/22' mask for 1022. This has, however, not been fully tested at this point.
