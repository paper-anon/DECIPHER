import subprocess
# Only works if system language is english or german

# Checks if all packages needed for a specific language are installed on the system
def is_package_installed(package_name, version):
    try:
        # Run apt-cache policy PACKAGENAME
        result = subprocess.run(
            ["apt-cache", "policy", package_name],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Check if the package is found and the version matches
        if result.returncode == 0:
            output = result.stdout
            installed_version = ""
            for line in output.splitlines():
                if "Installed:" in line or "Installiert:" in line:
                    print(line)
                    installed_version = line.split(":")[1].strip()
                    break
            return installed_version == version
        else:
            return False
    except Exception as e:
        print(f"Error: {e}")
        return False