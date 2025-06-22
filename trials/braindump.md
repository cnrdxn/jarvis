In my house there are a series of Govee smart plugs and a smart LED strip. Govee provides an API key and a method of controlling the devices via the API. The instructions to use this API can be found:
- https://developer.govee.com/reference/get-you-devices
- https://developer.govee.com/reference/control-you-devices
- https://developer.govee.com/reference/get-devices-status

Write me a tech spec that one can easily code from that includes instructions to build a class with methods that will:
- query all available device to control, and returns a json object of all devices in 2 forms dependent upon an argument passed: one that I (the developer) can read that includes all relevant info about the device, and one that just contains the device's human readable name (a name I set in the app) so that Jarvis can ingest it and understand it
- turn on plugs via their human readable name
- turn off plugs via their human readable name
- turn on LED strips via their human readable name
- turn off LED strips via their human readable name
no need for any control of the smart LED strip's hue's or brightness or anything yet. Write it out to techspec.md in the trials folder. Ignore the existing GoveeSkill you see in imports, as that has been deprecated since it does not work. Think hard.
