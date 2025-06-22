# fix up bashrc
# put this in there:

########################################################################
function gitsend {
    git status
    echo "Are you sure you want to continue? (y/n):"
    read answer
    if [ "$answer" = "y" ]; then
        git add .
        git commit -m "$1"
        git push
    else
        echo "Operation canceled."
    fi
}

function awake {
    cd ~/projects/house-butler/
    source butlerenv/bin/activate
    ssh-add
}

eval "$(ssh-agent -s)"
set -o vi

export EDITOR=vim
export ALSA_NO_WARN=1


# make the directory to house the repo
cd ~
mkdir projects/
cd projects/

# generate a key, which then copy to git
ssh-keygen

# once that's done, then run this stuff
cd ~/projects
git clone git@github.com:cnrdxn/house-butler.git
cd ~/projects/house-butler
python3 -m venv butlerenv
pip3 install -r peripherals/requirements_speaker.txt

# apt get fun times
sudo apt install libportaudio2 libportaudiocpp0 portaudio19-dev
