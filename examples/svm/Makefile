AS 			:= xivasm
ASFLAGS	:= -Iinclude

SRCS		:= $(wildcard *.s)
TARGETS	:= $(SRCS:.s=.cfg)

.PHONY: all clean

all: $(TARGETS)

%.cfg: %.s
	$(AS) $(ASFLAGS) $< -o $@

clean:
	$(RM) *.cfg
