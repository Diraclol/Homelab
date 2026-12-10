library ieee;
use ieee.std_logic_1164.all;

entity tb_shreg8 is
end entity;

architecture sim of tb_shreg8 is
  signal clk : std_logic := '0';
  signal rst : std_logic := '0';
  signal en  : std_logic := '0';
  signal q   : std_logic_vector(7 downto 0);
  signal done : boolean := false;
begin
  dut: entity work.shreg8 port map (clk => clk, rst => rst, en => en, q => q);

  clk <= not clk after 5 ns when not done else '0';

  stim: process
    variable errs : integer := 0;
    procedure tick is
    begin
      wait until rising_edge(clk);
      wait for 1 ns;
    end procedure;
    procedure chk(exp : std_logic_vector(7 downto 0); msg : string) is
    begin
      if q /= exp then
        errs := errs + 1;
        report "MISMATCH " & msg severity error;
      end if;
    end procedure;
  begin
    -- synchronous reset (with en='1': reset must win)
    rst <= '1'; en <= '1';
    tick; chk("00000001", "after reset edge");
    tick; chk("00000001", "reset held");
    rst <= '0';
    tick; chk("00000010", "rot1");
    tick; chk("00000100", "rot2");
    tick; chk("00001000", "rot3");
    en <= '0';
    tick; chk("00001000", "hold en=0 a");
    tick; chk("00001000", "hold en=0 b");
    en <= '1';
    tick; chk("00010000", "rot4");
    tick; chk("00100000", "rot5");
    tick; chk("01000000", "rot6");
    tick; chk("10000000", "rot7");
    tick; chk("00000001", "wrap");
    tick; chk("00000010", "after wrap");
    -- reset must be synchronous: asserting rst between edges must not change q
    wait for 2 ns;
    rst <= '1';
    wait for 1 ns;
    chk("00000010", "async reset check (should not reset before edge)");
    tick; chk("00000001", "sync reset applied");
    rst <= '0'; en <= '0';
    tick; chk("00000001", "hold after reset");
    report "TB_DONE ERRORS=" & integer'image(errs) severity note;
    done <= true;
    wait;
  end process;
end architecture;
