# Instructions for setting up a network that can connect to the antenna dome nodes

## General details

By default, the system is set up to require a specific network, this is to simplify the implementation and prevent the nodes from broadcasting data on public networks.
The network details are as follows:
- `name:`           [[to be decided]]
- `password:`       [[to be decided]]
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
